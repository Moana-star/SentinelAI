"""Dataset inspection helpers for labelled network-flow CSV files.

These functions inspect data without changing the original source file.
They are deliberately conservative: a dataset is not silently repaired
or re-labelled during inspection.
"""

from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from sentinelai_ml.schema_audit import audit_feature_schema


class DatasetValidationError(ValueError):
    """Raised when a dataset cannot safely enter the research pipeline."""


def read_column_names(csv_path: Path) -> list[str]:
    """Read and normalise the CSV header without loading the full dataset."""
    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
            header = next(csv.reader(file), None)
    except UnicodeDecodeError as exc:
        raise DatasetValidationError(
            "The CSV is not valid UTF-8. Check its encoding before continuing."
        ) from exc
    except OSError as exc:
        raise DatasetValidationError(f"Could not read file: {exc}") from exc

    if not header:
        raise DatasetValidationError("The CSV file is empty or has no header.")

    raw_names = [name.strip() for name in header]
    if any(not name for name in raw_names):
        raise DatasetValidationError("The CSV contains an empty column name.")

    # Pandas' default duplicate-header mangling is made explicit and stable.
    # This preserves every source column without editing the original CSV.
    seen: Counter[str] = Counter()
    names: list[str] = []
    used: set[str] = set()
    for name in raw_names:
        occurrence = seen[name]
        candidate = name if occurrence == 0 else f"{name}.{occurrence}"
        while candidate in used:
            occurrence += 1
            candidate = f"{name}.{occurrence}"
        seen[name] += 1
        used.add(candidate)
        names.append(candidate)

    return names


def calculate_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Return a SHA-256 checksum without loading the file into memory."""
    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        while chunk := file.read(chunk_size):
            digest.update(chunk)

    return digest.hexdigest()


def inspect_csv(
    csv_path: str | Path,
    target_column: str,
    chunk_size: int = 50_000,
) -> dict[str, Any]:
    """Inspect a labelled CSV in chunks and return a JSON-safe summary."""
    path = Path(csv_path).expanduser()

    if not path.exists() or not path.is_file():
        raise DatasetValidationError(f"Dataset file does not exist: {path}")
    if path.suffix.lower() != ".csv":
        raise DatasetValidationError("Only CSV files are supported at this stage.")
    if chunk_size < 1:
        raise DatasetValidationError("Chunk size must be a positive integer.")

    columns = read_column_names(path)
    cleaned_target = target_column.strip()

    if cleaned_target not in columns:
        raise DatasetValidationError(
            f"Target column '{cleaned_target}' was not found. "
            f"Available columns: {', '.join(columns)}"
        )

    row_count = 0
    missing_values = {column: 0 for column in columns}
    label_counts: Counter[str] = Counter()
    numeric_infinite_values = 0

    try:
        chunks = pd.read_csv(
            path,
            encoding="utf-8-sig",
            chunksize=chunk_size,
            names=columns,
            header=0,
            low_memory=False,
            skipinitialspace=True,
        )

        for chunk in chunks:
            chunk.columns = [str(column).strip() for column in chunk.columns]
            if list(chunk.columns) != columns:
                raise DatasetValidationError(
                    "The parsed CSV columns do not match the inspected header."
                )

            row_count += len(chunk)

            for column in columns:
                if column == cleaned_target:
                    target_values = chunk[column].astype("string").str.strip()
                    missing_mask = chunk[column].isna() | target_values.eq("")
                    missing_values[column] += int(missing_mask.sum())
                else:
                    missing_values[column] += int(chunk[column].isna().sum())

            labels = target_values.loc[~missing_mask]
            label_counts.update(labels.astype(str))

            numeric_columns = chunk.select_dtypes(include="number")
            if not numeric_columns.empty:
                numeric_infinite_values += int(
                    np.isinf(numeric_columns.to_numpy(dtype=float)).sum()
                )
    except UnicodeDecodeError as exc:
        raise DatasetValidationError(
            "The CSV contains text that is not valid UTF-8."
        ) from exc
    except pd.errors.ParserError as exc:
        raise DatasetValidationError(f"CSV parsing failed: {exc}") from exc
    except OSError as exc:
        raise DatasetValidationError(f"Could not read dataset: {exc}") from exc

    if row_count == 0:
        raise DatasetValidationError("The CSV contains a header but no data rows.")

    missing_target_rows = missing_values[cleaned_target]
    usable_label_count = sum(label_counts.values())

    with path.open("r", encoding="utf-8-sig", newline="") as source:
        raw_header = next(csv.reader(source), [])
    raw_counts = Counter(name.strip().casefold() for name in raw_header)
    duplicate_source_headers = [
        name.strip() for name in raw_header
        if raw_counts[name.strip().casefold()] > 1
    ]
    duplicate_source_headers = list(dict.fromkeys(duplicate_source_headers))
    schema_audit = audit_feature_schema(
        columns, target_column=cleaned_target,
        duplicate_source_headers=duplicate_source_headers,
    )

    return {
        "file_name": path.name,
        "file_size_bytes": path.stat().st_size,
        "sha256": calculate_sha256(path),
        "row_count": row_count,
        "column_count": len(columns),
        "columns": columns,
        "duplicate_source_headers": duplicate_source_headers,
        "target_column": cleaned_target,
        "missing_target_rows": missing_target_rows,
        "rows_with_usable_labels": usable_label_count,
        "class_distribution": dict(
            sorted(label_counts.items(), key=lambda item: item[0].casefold())
        ),
        "missing_values": missing_values,
        "numeric_infinite_values": numeric_infinite_values,
        "feature_schema_audit": schema_audit,
        "ready_for_training": (
            usable_label_count > 0
            and missing_target_rows == 0
            and len(label_counts) >= 2
        ),
        "requires_feature_cleaning": (
            any(
                count > 0
                for column, count in missing_values.items()
                if column != cleaned_target
            )
            or numeric_infinite_values > 0
        ),
        "notes": [
            "Inspection does not modify or clean the source dataset.",
            "Class labels are counted exactly as they appear after trimming whitespace.",
            "A successful inspection does not prove that the dataset is leakage-free.",
            "Review dataset provenance, feature meaning, duplicates and split design before training.",
            "Schema flags identify columns for manual leakage review; no columns are automatically excluded.",
        ],
    }
