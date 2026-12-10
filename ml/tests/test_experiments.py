import json

import numpy as np
import pandas as pd
import pytest

from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.splitting import create_stratified_split
from sentinelai_ml.experiments import run_baseline_experiment


def make_small_dataset():
    rng = np.random.default_rng(7)
    benign_count = 90
    attack_count = 60
    labels = np.array(["BENIGN"] * benign_count + ["DoS"] * attack_count)
    features = pd.DataFrame(
        {
            "duration": np.concatenate(
                [rng.normal(10, 2, benign_count), rng.normal(30, 5, attack_count)]
            ),
            "packet_count": np.concatenate(
                [rng.normal(4, 1, benign_count), rng.normal(15, 3, attack_count)]
            ),
            "protocol": ["tcp", "udp", "tcp"] * 50,
            "missing_feature": [np.nan if i % 13 == 0 else float(i % 5) for i in range(150)],
        }
    )
    split = create_stratified_split(labels, random_state=11)
    return features, labels, split


def test_baseline_experiment_selects_on_validation_and_reports_test():
    features, labels, split = make_small_dataset()

    result = run_baseline_experiment(
        features, labels, split, benign_label="BENIGN", n_estimators=20
    )

    assert result["summary"]["selection_metric"] == "validation_macro_f1"
    assert result["summary"]["selected_model"] in {
        "logistic_regression",
        "decision_tree",
        "random_forest",
    }
    assert 0.0 <= result["summary"]["final_test_results"]["accuracy"] <= 1.0
    assert 0.0 <= result["summary"]["final_test_results"]["roc_auc_ovr_macro"] <= 1.0
    assert 0.0 <= result["summary"]["final_test_results"]["pr_auc_macro"] <= 1.0
    assert result["summary"]["final_test_results"]["prediction_rows_per_second"] > 0
    assert result["summary"]["final_test_results"]["benign_rows"] > 0
    assert result["summary"]["final_test_results"]["false_alerts_per_10000_benign"] >= 0
    threshold = result["summary"]["threshold_selection"]
    assert threshold["validation_metrics"]["benign_false_positive_rate"] <= 0.01
    assert threshold["selected_threshold"] >= 0.0
    assert "binary_alert_metrics" in result["summary"]["final_test_results"]
    transfer = result["summary"]["final_test_results"]["threshold_transfer_assessment"]
    assert transfer["status"] in {"target_met", "target_not_met", "external_test_unavailable"}
    if transfer["external_test_fpr"] is not None:
        assert transfer["external_test_fpr_cap_met"] == (
            transfer["external_test_fpr"] <= transfer["validation_fpr_cap"]
        )
        assert transfer["external_test_fpr_delta"] == pytest.approx(
            transfer["external_test_fpr"] - transfer["validation_fpr"]
        )
    assert transfer["interpretation"]
    json.dumps(result["summary"])


def test_preprocessing_pipeline_handles_unseen_categories():
    features, labels, split = make_small_dataset()
    features.loc[features.index[-1], "protocol"] = "new-protocol"

    result = run_baseline_experiment(
        features, labels, split, benign_label="BENIGN", n_estimators=10
    )

    assert result["model"] is not None


def test_missing_benign_label_is_rejected():
    features, labels, split = make_small_dataset()

    with pytest.raises(DatasetValidationError, match="Benign label"):
        run_baseline_experiment(
            features, labels, split, benign_label="normal", n_estimators=10
        )


def test_target_proxy_column_can_be_explicitly_excluded():
    features, labels, split = make_small_dataset()
    features["source_identifier"] = np.arange(len(features))

    result = run_baseline_experiment(
        features,
        labels,
        split,
        benign_label="BENIGN",
        excluded_columns=("source_identifier",),
        n_estimators=10,
    )

    assert "source_identifier" not in result["summary"]["feature_columns"]
    assert result["summary"]["excluded_columns"] == ["source_identifier"]


def test_overlapping_split_indices_are_rejected():
    features, labels, split = make_small_dataset()
    split["test"] = split["train"].copy()

    with pytest.raises(DatasetValidationError, match="disjoint"):
        run_baseline_experiment(
            features, labels, split, benign_label="BENIGN", n_estimators=10
        )


def test_infinite_features_are_handled_without_mutating_input():
    features, labels, split = make_small_dataset()
    features.loc[0, "duration"] = np.inf
    original = features.copy(deep=True)

    result = run_baseline_experiment(
        features, labels, split, benign_label="BENIGN", n_estimators=10
    )

    assert np.isinf(features.loc[0, "duration"])
    assert result["summary"]["final_test_results"]["accuracy"] >= 0
    pd.testing.assert_frame_equal(features, original)



def test_invalid_false_positive_rate_limit_is_rejected():
    features, labels, split = make_small_dataset()

    with pytest.raises(DatasetValidationError, match="max_benign_fpr"):
        run_baseline_experiment(
            features,
            labels,
            split,
            benign_label="BENIGN",
            max_benign_fpr=1.5,
            n_estimators=10,
        )
