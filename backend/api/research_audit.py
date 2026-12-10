"""Streaming research-quality audit for labelled network-flow CSV datasets."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from statistics import StatisticsError, correlation
import sqlite3
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any


def audit_research_csv(path: str | Path, *, target_column: str) -> dict[str, Any]:
    """Inspect duplicates, missing/infinite numeric values and selected feature risks.

    Uses a temporary SQLite index for duplicate-row counting so the full dataset
    is never held in memory. This is an audit aid, not a leakage proof or approval.
    """
    source = Path(path)
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        try:
            raw_headers = [item.strip() for item in next(reader)]
        except StopIteration as exc:
            raise ValueError("The CSV is empty; research audit cannot run.") from exc

        # Match the upload inspector's stable names for literally repeated headers.
        occurrences: Counter[str] = Counter()
        headers = []
        for raw_name in raw_headers:
            occurrence = occurrences[raw_name]
            headers.append(raw_name if occurrence == 0 else f"{raw_name}.{occurrence}")
            occurrences[raw_name] += 1

        if target_column not in headers:
            raise ValueError(f"Target column '{target_column}' is not present in the CSV.")
        target_index = headers.index(target_column)
        duplicate_pair = None
        if "Fwd Header Length" in headers and "Fwd Header Length.1" in headers:
            duplicate_pair = (headers.index("Fwd Header Length"), headers.index("Fwd Header Length.1"))

        port_index = headers.index("Destination Port") if "Destination Port" in headers else None
        numeric_candidates = [True] * len(headers)
        missing = [0] * len(headers)
        infinite = [0] * len(headers)
        numeric_seen = [0] * len(headers)
        duplicate_pair_equal = 0
        duplicate_pair_compared = 0
        port_labels: dict[str, Counter[str]] = {}
        port_values: set[str] = set()
        rows = 0
        sample_limit = 5000
        sample_indices = [index for index in range(len(headers)) if index != target_index][:150]
        sample_positions = {column_index: position for position, column_index in enumerate(sample_indices)}
        sampled_numeric_rows: list[list[float]] = []
        sample_rng = random.Random(42)
        duplicate_rows = 0
        duplicate_feature_rows = 0
        conflicting_label_duplicate_rows = 0
        conflicting_label_duplicate_groups = 0

        with tempfile.TemporaryDirectory(prefix="sentinelai-research-audit-") as directory:
            db = sqlite3.connect(str(Path(directory) / "rows.sqlite3"))
            db.execute("CREATE TABLE seen (digest TEXT PRIMARY KEY)")
            db.execute(
                "CREATE TABLE feature_labels ("
                "digest TEXT PRIMARY KEY, first_label TEXT NOT NULL, conflicting INTEGER NOT NULL DEFAULT 0)"
            )
            for row in reader:
                if not row or all(not value.strip() for value in row):
                    continue
                if len(row) != len(headers):
                    raise ValueError(f"Malformed CSV row encountered at data row {rows + 1}.")
                rows += 1
                canonical = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                try:
                    db.execute("INSERT INTO seen(digest) VALUES (?)", (digest,))
                except sqlite3.IntegrityError:
                    duplicate_rows += 1

                label_value = row[target_index].strip()
                feature_values = [value for index, value in enumerate(row) if index != target_index]
                feature_canonical = json.dumps(feature_values, ensure_ascii=False, separators=(",", ":"))
                feature_digest = hashlib.sha256(feature_canonical.encode("utf-8")).hexdigest()
                previous = db.execute(
                    "SELECT first_label, conflicting FROM feature_labels WHERE digest = ?",
                    (feature_digest,),
                ).fetchone()
                if previous is None:
                    db.execute(
                        "INSERT INTO feature_labels(digest, first_label) VALUES (?, ?)",
                        (feature_digest, label_value),
                    )
                else:
                    duplicate_feature_rows += 1
                    if previous[0] != label_value:
                        conflicting_label_duplicate_rows += 1
                        if not previous[1]:
                            db.execute(
                                "UPDATE feature_labels SET conflicting = 1 WHERE digest = ?",
                                (feature_digest,),
                            )

                sampled_row = [math.nan] * len(sample_indices)
                for index, value in enumerate(row):
                    value = value.strip()
                    if not value:
                        missing[index] += 1
                        continue
                    try:
                        number = float(value)
                    except ValueError:
                        numeric_candidates[index] = False
                        continue
                    numeric_seen[index] += 1
                    if not math.isfinite(number):
                        infinite[index] += 1
                    elif index in sample_positions:
                        sampled_row[sample_positions[index]] = number

                if duplicate_pair:
                    left, right = duplicate_pair
                    duplicate_pair_compared += 1
                    if row[left].strip() == row[right].strip():
                        duplicate_pair_equal += 1

                if len(sampled_numeric_rows) < sample_limit:
                    sampled_numeric_rows.append(sampled_row)
                else:
                    replacement = sample_rng.randrange(rows)
                    if replacement < sample_limit:
                        sampled_numeric_rows[replacement] = sampled_row

                if port_index is not None:
                    port = row[port_index].strip()
                    label = label_value
                    if port:
                        port_values.add(port)
                        counts = port_labels.setdefault(port, Counter())
                        counts[label] += 1
            conflicting_label_duplicate_groups = db.execute(
                "SELECT COUNT(*) FROM feature_labels WHERE conflicting = 1"
            ).fetchone()[0]
            db.close()

    numeric_findings = []
    for index, name in enumerate(headers):
        if name == target_column:
            continue
        if numeric_candidates[index] and numeric_seen[index]:
            numeric_findings.append({
                "column": name,
                "missing_values": missing[index],
                "infinite_values": infinite[index],
            })

    findings = []
    numeric_column_indices = [
        index for index in sample_indices
        if numeric_candidates[index] and numeric_seen[index]
    ]
    numeric_column_limit = 100
    truncated_numeric_columns = len(numeric_column_indices) > numeric_column_limit
    numeric_column_indices = numeric_column_indices[:numeric_column_limit]
    numeric_redundancy = {
        "method": "pearson",
        "threshold": 0.995,
        "sample_method": "deterministic_reservoir",
        "sample_size": len(sampled_numeric_rows),
        "numeric_features_examined": len(numeric_column_indices),
        "numeric_features_truncated": truncated_numeric_columns or len(sample_indices) < (len(headers) - 1),
        "high_correlation_pairs": [],
        "limitations": [
            "Only numeric columns are included; categorical and nonlinear relationships are not assessed.",
            "Correlation is a review signal and does not establish duplicate information or leakage.",
            "A deterministic sample may miss rare or localised relationships.",
        ],
    }
    if len(numeric_column_indices) >= 2 and len(sampled_numeric_rows) >= 20:
        for left_position, left_index in enumerate(numeric_column_indices):
            left_sample_position = sample_positions[left_index]
            for right_index in numeric_column_indices[left_position + 1:]:
                right_sample_position = sample_positions[right_index]
                valid_pairs = [
                    (row[left_sample_position], row[right_sample_position])
                    for row in sampled_numeric_rows
                    if math.isfinite(row[left_sample_position])
                    and math.isfinite(row[right_sample_position])
                ]
                if len(valid_pairs) < 20:
                    continue
                left_valid = [pair[0] for pair in valid_pairs]
                right_valid = [pair[1] for pair in valid_pairs]
                try:
                    coefficient = float(correlation(left_valid, right_valid))
                except StatisticsError:
                    continue
                if math.isfinite(coefficient) and abs(coefficient) >= 0.995:
                    pair = {
                        "left_column": headers[left_index],
                        "right_column": headers[right_index],
                        "pearson_correlation": round(coefficient, 6),
                        "absolute_correlation": round(abs(coefficient), 6),
                        "sample_rows_compared": len(valid_pairs),
                        "severity": "review",
                        "recommendation": "Inspect feature derivation and retain an explicit keep/exclude rationale; no column was removed automatically.",
                    }
                    numeric_redundancy["high_correlation_pairs"].append(pair)
                    findings.append({
                        "severity": "review",
                        "column": headers[right_index],
                        "related_column": headers[left_index],
                        "finding": "Numeric features are highly correlated in the deterministic audit sample.",
                        "pearson_correlation": round(coefficient, 6),
                        "sample_rows_compared": len(valid_pairs),
                        "recommendation": pair["recommendation"],
                    })
    numeric_redundancy["high_correlation_pair_count"] = len(numeric_redundancy["high_correlation_pairs"])

    port_summary = None
    if port_index is not None:
        top_ports = []
        for port, labels in sorted(
            port_labels.items(), key=lambda item: sum(item[1].values()), reverse=True
        )[:10]:
            top_ports.append({
                "port": port,
                "rows": sum(labels.values()),
                "label_counts": dict(labels.most_common(8)),
            })
        port_summary = {
            "distinct_nonempty_ports": len(port_values),
            "most_frequent_ports_by_label": top_ports,
            "interpretation": (
                "Descriptive association only. Destination Port may encode capture/scenario "
                "structure; compare models with and without it and use group/time-aware splits."
            ),
        }

    duplicate_feature_comparison = None
    if duplicate_feature_rows:
        findings.append({
            "severity": "review",
            "column": "__feature_rows__",
            "finding": "Repeated feature vectors were compared without the target label.",
            "duplicate_feature_rows_after_first_occurrence": duplicate_feature_rows,
            "conflicting_label_duplicate_rows": conflicting_label_duplicate_rows,
            "conflicting_label_duplicate_groups": conflicting_label_duplicate_groups,
            "recommendation": (
                "Inspect feature-identical records with different labels before splitting or training; "
                "resolve label conflicts using documented source evidence."
            ),
        })
    if duplicate_pair:
        duplicate_feature_comparison = {
            "severity": "review",
            "column": "Fwd Header Length.1",
            "finding": "Compared against Fwd Header Length across every data row.",
            "equal_rows": duplicate_pair_equal,
            "compared_rows": duplicate_pair_compared,
            "exact_match": duplicate_pair_compared > 0 and duplicate_pair_equal == duplicate_pair_compared,
            "recommendation": (
                "Exclude the suffixed column from the primary experiment if exact_match is true; "
                "retain the comparison result in the experiment record."
            ),
        }
        findings.append(duplicate_feature_comparison)
    if duplicate_rows:
        findings.append({
            "severity": "review",
            "column": "__rows__",
            "finding": "Exact duplicate full CSV rows detected.",
            "duplicate_rows_after_first_occurrence": duplicate_rows,
            "recommendation": "Investigate duplicates and document the chosen handling before splitting.",
        })
    if port_summary:
        findings.append({
            "severity": "review",
            "column": "Destination Port",
            "finding": "Potential capture/scenario association risk; no automatic exclusion was applied.",
            "recommendation": "Run a documented with/without-port comparison using group-aware evaluation.",
        })

    return {
        "audit_version": 3,
        "state": "completed",
        "rows_examined": rows,
        "target_column": target_column,
        "exact_duplicate_rows_after_first_occurrence": duplicate_rows,
        "duplicate_feature_rows_after_first_occurrence": duplicate_feature_rows,
        "conflicting_label_duplicate_rows": conflicting_label_duplicate_rows,
        "conflicting_label_duplicate_groups": conflicting_label_duplicate_groups,
        "numeric_missing_and_infinite": numeric_findings,
        "numeric_feature_redundancy": numeric_redundancy,
        "duplicate_feature_comparison": duplicate_feature_comparison,
        "destination_port_analysis": port_summary,
        "findings": findings,
        "limitations": [
            "This audit does not prove absence of temporal, host, capture or scenario leakage.",
            "This CSV does not contain a complete network five-tuple, so cross-split flow overlap is not established here.",
            "Exact duplicate rows are counted across all columns including the target label.",
            "Feature-vector duplicates compare exact parsed feature strings with the target label excluded; this does not establish temporal or session overlap.",
            "No feature was automatically removed and no research approval or model training was performed.",
            "Dataset provenance and licence still require source-level human verification.",
        ],
        "human_review_required": True,
    }
