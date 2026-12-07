"""Conservative feature-schema risk flags for intrusion-detection datasets.

This module identifies columns that deserve manual leakage review. It never
automatically removes a feature or claims that a flagged column is leakage.
"""
from __future__ import annotations

import re
from typing import Any, Iterable


def _normalise(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(name).strip().casefold()).strip()


def audit_feature_schema(
    columns: Iterable[str], *, target_column: str,
    duplicate_source_headers: Iterable[str] = (),
) -> dict[str, Any]:
    """Flag likely identifiers, timestamps and label proxies for human review."""
    target = _normalise(target_column)
    findings: list[dict[str, str]] = []

    patterns = (
        (
            "high",
            "identifier",
            re.compile(r"\b(id|flow id|flowid|record id|row id|session id|capture id|"
                       r"connection id|packet id|src ip|dst ip|source ip|destination ip|"
                       r"source address|destination address|src address|dst address)\b"),
            "May identify a host, flow, capture or record and allow memorisation or split overlap.",
        ),
        (
            "high",
            "timestamp",
            re.compile(r"\b(timestamp|time stamp|date time|datetime|flow start|flow end|"
                       r"start time|end time|first seen|last seen)\b"),
            "May encode capture chronology or attack scheduling; assess time-based validation.",
        ),
        (
            "high",
            "possible_target_proxy",
            re.compile(r"\b(attack|is attack|attack type|label|class|target|category|"
                       r"subcategory|malicious|benign|intrusion)\b"),
            "May directly or indirectly encode the target; verify its documented meaning.",
        ),
        (
            "medium",
            "endpoint_or_capture_context",
            re.compile(r"\b(src port|dst port|source port|destination port|"
                       r"source host|destination host|host|capture|pcap|file name)\b"),
            "May encode scenario or capture-specific information; assess generalisation risk.",
        ),
    )

    column_list = [str(column) for column in columns]
    duplicate_names = {_normalise(name) for name in duplicate_source_headers}
    for column in column_list:
        normalised = _normalise(column)
        if normalised == target:
            continue
        duplicate_base = re.sub(r"\.\d+$", "", str(column))
        if duplicate_base != str(column) and _normalise(duplicate_base) in duplicate_names:
            findings.append({
                "column": str(column),
                "severity": "medium",
                "category": "duplicate_source_column",
                "reason": f"The source CSV repeats the '{duplicate_base}' header. Review whether this duplicated measurement should be retained.",
                "action": "manual_review_before_training",
            })
            continue
        for severity, category, pattern, reason in patterns:
            if pattern.search(normalised):
                findings.append(
                    {
                        "column": str(column),
                        "severity": severity,
                        "category": category,
                        "reason": reason,
                        "action": "manual_review_before_training",
                    }
                )
                break

    return {
        "review_required": bool(findings),
        "flagged_feature_count": len(findings),
        "findings": findings,
        "automatic_exclusions": [],
        "notes": [
            "Flags are conservative review prompts, not proof of data leakage.",
            "No feature is automatically removed.",
            "Document each keep/exclude decision using dataset documentation and the research protocol.",
        ],
    }
