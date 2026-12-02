import json
import numpy as np
import pandas as pd
import pytest
from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.leakage_audit import audit_dataset_leakage


def split():
    return {"train": np.array([0, 1]), "validation": np.array([2, 3]), "test": np.array([4, 5])}


def test_duplicate_feature_rows_across_splits_are_detected():
    frame = pd.DataFrame({"duration": [10, 20, 10, 30, 40, 50], "protocol": ["TCP", "UDP", "TCP", "TCP", "UDP", "TCP"], "Label": ["BENIGN", "DoS", "BENIGN", "DoS", "BENIGN", "DoS"]})
    report = audit_dataset_leakage(frame, target_column="Label", split=split())
    assert report["duplicates"]["feature_repeated_rows_after_first"] == 1
    assert report["cross_split_feature_duplicates"]["duplicate_groups_spanning_splits"] == 1


def test_group_overlap_and_temporal_order_risk_are_detected():
    frame = pd.DataFrame({
        "flow": [1, 2, 1, 3, 4, 5],
        "time": ["2026-01-01T00:00:00Z", "2026-01-01T00:01:00Z", "2025-12-31T23:59:30Z", "2026-01-01T00:03:00Z", "2026-01-01T00:04:00Z", "2026-01-01T00:05:00Z"],
        "duration": [1, 2, 3, 4, 5, 6], "Label": ["BENIGN", "DoS", "BENIGN", "DoS", "BENIGN", "DoS"],
    })
    report = audit_dataset_leakage(frame, target_column="Label", split=split(), group_columns=["flow"], timestamp_column="time")
    assert report["group_overlap"]["groups_spanning_splits"] == 1
    assert report["temporal"]["chronologically_ordered_non_overlapping"] is False


def test_clean_chronological_split_and_json_serialisation():
    frame = pd.DataFrame({
        "duration": [1, 2, 3, 4, 5, 6],
        "time": ["2026-01-01T00:00:00Z", "2026-01-01T00:01:00Z", "2026-01-02T00:00:00Z", "2026-01-02T00:01:00Z", "2026-01-03T00:00:00Z", "2026-01-03T00:01:00Z"],
        "Label": ["BENIGN", "DoS", "BENIGN", "DoS", "BENIGN", "DoS"],
    })
    report = audit_dataset_leakage(frame, target_column="Label", split=split(), timestamp_column="time")
    assert report["temporal"]["chronologically_ordered_non_overlapping"] is True
    assert json.loads(json.dumps(report))["row_count"] == 6


def test_target_cannot_be_used_as_duplicate_feature():
    frame = pd.DataFrame({"duration": [1, 2], "Label": ["a", "b"]})
    with pytest.raises(DatasetValidationError, match="exclude the target"):
        audit_dataset_leakage(frame, target_column="Label", duplicate_feature_columns=["Label"])


def test_split_must_cover_all_rows_once():
    frame = pd.DataFrame({"duration": [1, 2, 3], "Label": ["a", "b", "a"]})
    with pytest.raises(DatasetValidationError, match="cover every dataset row"):
        audit_dataset_leakage(frame, target_column="Label", split={"train": [0], "validation": [1], "test": [1, 2]})
