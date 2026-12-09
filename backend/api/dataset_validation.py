"""Bounded, streaming CSV inspection for uploaded benchmark files."""
from __future__ import annotations

import csv
import hashlib
import io
import re
from collections import Counter
from typing import Any

from django.core.files.uploadedfile import UploadedFile
from sentinelai_ml.schema_audit import audit_feature_schema


class DatasetUploadError(ValueError):
    """Raised when an uploaded CSV is structurally unsafe or unreadable."""


def _normalise_column(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.strip().casefold()).strip()


def inspect_uploaded_csv(
    uploaded_file: UploadedFile, *, target_column: str
) -> dict[str, Any]:
    """Hash and inspect a CSV in streaming mode without loading it into memory."""
    if not uploaded_file.name.lower().endswith(".csv"):
        raise DatasetUploadError("Only .csv files are accepted.")
    if not target_column.strip():
        raise DatasetUploadError("A target column name is required.")

    digest = hashlib.sha256()
    for chunk in uploaded_file.chunks():
        digest.update(chunk)
    checksum = digest.hexdigest()
    uploaded_file.seek(0)

    try:
        # Django FieldFile wraps the storage-returned ContentFile. Unwrap one
        # layer so TextIOWrapper receives the underlying binary stream (BytesIO
        # for private Vercel Blob reads), not Django's File wrapper.
        raw_stream = uploaded_file.file
        raw_stream = getattr(raw_stream, "file", raw_stream)
        text_stream = io.TextIOWrapper(raw_stream, encoding="utf-8-sig", newline="")
        reader = csv.reader(text_stream)
        try:
            raw_header = next(reader)
        except StopIteration as exc:
            raise DatasetUploadError("The CSV file is empty.") from exc

        raw_columns = [value.strip() for value in raw_header]
        if not raw_columns or any(not value for value in raw_columns):
            raise DatasetUploadError("Every CSV column must have a non-empty name.")

        # Preserve literally repeated source headers with deterministic suffixes.
        # Distinct headers that collapse to the same case/punctuation-normalised
        # name are ambiguous and must be rejected rather than silently renamed.
        seen_exact: Counter[str] = Counter()
        columns: list[str] = []
        used_normalised: set[str] = set()
        for value in raw_columns:
            occurrence = seen_exact[value]
            candidate = value if occurrence == 0 else f"{value}.{occurrence}"
            normalised_candidate = _normalise_column(candidate)

            if occurrence == 0 and normalised_candidate in used_normalised:
                raise DatasetUploadError(
                    "Two different CSV headers become identical after case and punctuation normalisation. "
                    "Rename the ambiguous columns before uploading."
                )

            while normalised_candidate in used_normalised:
                occurrence += 1
                candidate = f"{value}.{occurrence}"
                normalised_candidate = _normalise_column(candidate)

            seen_exact[value] += 1
            columns.append(candidate)
            used_normalised.add(normalised_candidate)

        normalised = [_normalise_column(value) for value in columns]

        target_normalised = _normalise_column(target_column)
        try:
            target_index = normalised.index(target_normalised)
        except ValueError as exc:
            raise DatasetUploadError(
                f"Target column '{target_column}' was not found in the CSV header."
            ) from exc

        row_count = 0
        missing_target_rows = 0
        malformed_rows = 0
        labels: Counter[str] = Counter()
        for row in reader:
            if not row or all(not value.strip() for value in row):
                continue
            if len(row) != len(columns):
                malformed_rows += 1
                continue
            row_count += 1
            label = row[target_index].strip()
            if not label:
                missing_target_rows += 1
            else:
                labels[label] += 1
                if len(labels) > 1000:
                    raise DatasetUploadError("The target column contains more than 1,000 distinct labels.")

        if malformed_rows:
            raise DatasetUploadError(
                f"The CSV contains {malformed_rows} rows with a different number of fields than the header."
            )
    except UnicodeDecodeError as exc:
        raise DatasetUploadError("The CSV must use UTF-8 text encoding.") from exc
    except csv.Error as exc:
        raise DatasetUploadError(f"The CSV could not be parsed: {exc}") from exc
    finally:
        try:
            text_stream.detach()
        except (UnboundLocalError, ValueError):
            pass
        uploaded_file.seek(0)

    raw_counts = Counter(value.casefold() for value in raw_columns)
    duplicate_source_headers = list(dict.fromkeys(
        value for value in raw_columns if raw_counts[value.casefold()] > 1
    ))
    basic_checks_passed = (
        row_count > 0 and missing_target_rows == 0 and len(labels) >= 2
    )
    return {
        "file_name": uploaded_file.name,
        "sha256": checksum,
        "row_count": row_count,
        "column_count": len(columns),
        "feature_count": len(columns) - 1,
        "columns": columns,
        "duplicate_source_headers": duplicate_source_headers,
        "target_column": columns[target_index],
        "feature_schema_audit": audit_feature_schema(
            columns, target_column=columns[target_index],
            duplicate_source_headers=duplicate_source_headers,
        ),
        "missing_target_rows": missing_target_rows,
        "class_distribution": dict(sorted(labels.items())),
        "distinct_label_count": len(labels),
        "basic_checks_passed": basic_checks_passed,
        "notes": [
            "Checks cover CSV structure and target-label completeness only.",
            "Feature schema flags are review prompts only; duplicate-flow checks, capture/time leakage review and research approval remain separate steps.",
            "The source file is preserved unchanged; this inspection does not train a model.",
        ],
    }
