import numpy as np
import pandas as pd
import pytest

from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.feature_relationships import audit_feature_relationships


def test_categorical_association_is_reported_and_target_excluded():
    frame = pd.DataFrame({
        "protocol": ["TCP", "UDP"] * 100,
        "service": ["web", "dns"] * 100,
        "target": ["benign", "attack"] * 100,
    })
    report = audit_feature_relationships(frame, target_column="target")
    assert report["target_excluded"] == "target"
    assert report["pair_count"] == 1
    assert report["top_relationships"][0]["metric"] == "bias_corrected_cramers_v"


def test_nonlinear_numeric_relationship_uses_mutual_information():
    x = np.linspace(-3, 3, 600)
    frame = pd.DataFrame({
        "x": x,
        "x_squared": x ** 2,
        "target": (x > 0).astype(int),
    })
    report = audit_feature_relationships(frame, target_column="target")
    pair = report["top_relationships"][0]
    assert pair["metric"] == "mutual_information_nats"
    assert pair["score"] > 0.05
    assert pair["strong_association"] is None


def test_mixed_categorical_numeric_relationship_is_reported():
    frame = pd.DataFrame({
        "kind": ["a"] * 100 + ["b"] * 100,
        "amount": [1.0] * 100 + [10.0] * 100,
        "target": [0, 1] * 100,
    })
    report = audit_feature_relationships(frame, target_column="target")
    assert report["top_relationships"][0]["metric"] == "correlation_ratio_eta"


def test_high_cardinality_identifier_is_excluded():
    frame = pd.DataFrame({
        "identifier": [f"id-{i}" for i in range(200)],
        "numeric": np.arange(200),
        "other": np.arange(200) ** 2,
        "target": [0, 1] * 100,
    })
    report = audit_feature_relationships(frame, target_column="target")
    assert any(item["column"] == "identifier" for item in report["excluded_features"])


def test_requires_two_non_target_features_and_valid_limits():
    frame = pd.DataFrame({"only_feature": [1, 2, 3], "target": [0, 1, 0]})
    with pytest.raises(DatasetValidationError, match="two non-target"):
        audit_feature_relationships(frame, target_column="target")
