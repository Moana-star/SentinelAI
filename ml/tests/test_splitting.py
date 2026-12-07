import numpy as np
import pandas as pd
import pytest

from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.splitting import create_stratified_split


def test_split_is_disjoint_exhaustive_and_reproducible():
    labels = pd.Series(["BENIGN"] * 60 + ["DoS"] * 30 + ["PortScan"] * 30)

    first = create_stratified_split(labels, random_state=17)
    second = create_stratified_split(labels, random_state=17)

    for name in ("train", "validation", "test"):
        assert np.array_equal(first[name], second[name])

    combined = np.concatenate(
        [first["train"], first["validation"], first["test"]]
    )
    assert len(np.unique(combined)) == len(labels)
    assert np.array_equal(np.sort(combined), np.arange(len(labels)))
    assert first["row_counts"] == {
        "train": 84,
        "validation": 18,
        "test": 18,
        "total": 120,
    }


def test_split_preserves_approximate_class_proportions():
    labels = ["BENIGN"] * 100 + ["DoS"] * 50

    result = create_stratified_split(labels)

    for split_name in ("train", "validation", "test"):
        counts = result["class_counts"][split_name]
        assert counts["BENIGN"] / counts["DoS"] == pytest.approx(2.0, abs=0.15)


def test_missing_target_labels_are_rejected():
    with pytest.raises(DatasetValidationError, match="missing values"):
        create_stratified_split(["BENIGN", None, "DoS", "BENIGN", "DoS"])


def test_blank_target_labels_are_rejected():
    with pytest.raises(DatasetValidationError, match="blank values"):
        create_stratified_split(["BENIGN", " ", "DoS", "BENIGN", "DoS"])


def test_one_class_is_rejected():
    with pytest.raises(DatasetValidationError, match="two target classes"):
        create_stratified_split(["BENIGN"] * 12)


def test_classes_with_too_few_rows_are_rejected():
    with pytest.raises(DatasetValidationError, match="at least three rows"):
        create_stratified_split(["BENIGN"] * 10 + ["rare"] * 2)


def test_invalid_split_fractions_are_rejected():
    with pytest.raises(DatasetValidationError, match="sum to 1"):
        create_stratified_split(
            ["normal"] * 10 + ["attack"] * 10,
            train_fraction=0.6,
            validation_fraction=0.2,
            test_fraction=0.3,
        )


def test_split_sizes_must_be_positive():
    with pytest.raises(DatasetValidationError, match="between 0 and 1"):
        create_stratified_split(
            ["normal"] * 10 + ["attack"] * 10,
            train_fraction=1.0,
            validation_fraction=0.0,
            test_fraction=0.0,
        )


def test_split_metadata_is_json_serialisable():
    import json

    result = create_stratified_split(["normal"] * 20 + ["attack"] * 20)

    serialised = json.loads(
        json.dumps(
            {
                key: value.tolist() if isinstance(value, np.ndarray) else value
                for key, value in result.items()
            }
        )
    )
    assert serialised["method"] == "two-stage stratified random row split"


def test_group_aware_split_keeps_identical_feature_groups_together():
    labels = pd.Series(["BENIGN"] * 100 + ["DoS"] * 100)
    groups = np.repeat(np.arange(100), 2)

    first = create_stratified_split(labels, random_state=17, groups=groups)
    second = create_stratified_split(labels, random_state=17, groups=groups)

    for name in ("train", "validation", "test"):
        assert np.array_equal(first[name], second[name])
        assert set(labels.iloc[first[name]].unique()) == {"BENIGN", "DoS"}

    split_groups = [
        set(groups[first[name]].tolist())
        for name in ("train", "validation", "test")
    ]
    assert not (split_groups[0] & split_groups[1])
    assert not (split_groups[0] & split_groups[2])
    assert not (split_groups[1] & split_groups[2])
    assert first["group_counts"]["total"] == 100
    assert first["method"].startswith("two-stage group shuffle split")
