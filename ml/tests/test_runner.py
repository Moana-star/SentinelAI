import json

import numpy as np
import pandas as pd
import pytest

from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.runner import load_feature_decisions, run_recorded_experiment


def test_feature_decisions_require_every_flag_and_a_reason(tmp_path):
    path = tmp_path / "decisions.json"
    findings = [
        {"column": "Flow ID"},
        {"column": "Timestamp"},
    ]
    path.write_text(
        json.dumps({
            "Flow ID": {"decision": "exclude", "reason": "Unique flow identifier."},
            "Timestamp": {"decision": "keep", "reason": "Retained for this documented baseline."},
        }),
        encoding="utf-8",
    )

    decisions, excluded = load_feature_decisions(path, findings)

    assert decisions["Timestamp"]["decision"] == "keep"
    assert excluded == ("Flow ID",)


def test_feature_decisions_reject_missing_or_unknown_columns(tmp_path):
    path = tmp_path / "decisions.json"
    path.write_text(
        json.dumps({"Flow ID": {"decision": "exclude", "reason": "Identifier."}}),
        encoding="utf-8",
    )

    with pytest.raises(DatasetValidationError, match="missing decisions"):
        load_feature_decisions(
            path, [{"column": "Flow ID"}, {"column": "Timestamp"}]
        )


def test_feature_decisions_reject_empty_rationale(tmp_path):
    path = tmp_path / "decisions.json"
    path.write_text(
        json.dumps({"Flow ID": {"decision": "exclude", "reason": "  "}}),
        encoding="utf-8",
    )

    with pytest.raises(DatasetValidationError, match="rationale"):
        load_feature_decisions(path, [{"column": "Flow ID"}])


def test_recorded_runner_saves_model_and_provenance_without_mutating_source(tmp_path):
    rng = np.random.default_rng(31)
    count = 150
    dataset = tmp_path / "flows.csv"
    decisions = tmp_path / "decisions.json"
    output = tmp_path / "artifacts"
    labels = np.array(["BENIGN"] * 90 + ["DoS"] * 60)
    frame = pd.DataFrame({
        "duration": np.r_[rng.normal(10, 2, 90), rng.normal(30, 4, 60)],
        "packet_count": np.r_[rng.normal(3, 1, 90), rng.normal(15, 3, 60)],
        "protocol": ["tcp", "udp", "tcp"] * 50,
        "Flow ID": [f"flow-{i}" for i in range(count)],
        "Label": labels,
    })
    frame.to_csv(dataset, index=False)
    original_checksum = __import__(
        "hashlib"
    ).sha256(dataset.read_bytes()).hexdigest()
    decisions.write_text(
        json.dumps({
            "Flow ID": {
                "decision": "exclude",
                "reason": "Unique row/flow identifier; excluded to reduce memorisation risk.",
            }
        }),
        encoding="utf-8",
    )

    result = run_recorded_experiment(
        dataset,
        target_column="Label",
        benign_label="BENIGN",
        decisions_path=decisions,
        provenance={
            "dataset_name": "Synthetic test fixture",
            "dataset_version": "test-v1",
            "source_url": "https://example.org/synthetic",
            "licence": "Synthetic test data",
            "download_date": "2026-12-02",
        },
        output_dir=output,
        random_state=13,
        n_estimators=10,
    )

    assert dataset.exists()
    assert __import__("hashlib").sha256(dataset.read_bytes()).hexdigest() == original_checksum
    assert result["model_path"].endswith(".joblib")
    assert result["summary_path"].endswith(".json")
    assert output.joinpath(PathName(result["model_path"])).is_file()
    saved = json.loads(output.joinpath(PathName(result["summary_path"])).read_text(encoding="utf-8"))
    assert saved["dataset_provenance"]["sha256"] == original_checksum
    assert saved["feature_review"]["excluded_columns"] == ["Flow ID"]
    assert saved["leakage_audit"]["split_supplied"] is True
    assert "cross_split_feature_duplicates" in saved["leakage_audit"]
    assert saved["experiment"]["selected_model"] in {
        "logistic_regression", "decision_tree", "random_forest"
    }
    assert saved["research_status"] == "experiment_recorded_not_independently_audited"


def PathName(value):
    from pathlib import Path
    return Path(value).name


def test_recorded_runner_preserves_official_external_test_partition(tmp_path):
    rng = np.random.default_rng(902)
    training_file = tmp_path / "unsw-training.csv"
    test_file = tmp_path / "unsw-test.csv"
    decisions = tmp_path / "unsw-decisions.json"
    output = tmp_path / "external-artifacts"

    def make_frame(count, benign_count, prefix):
        labels = np.array(["0"] * benign_count + ["1"] * (count - benign_count))
        return pd.DataFrame({
            "dur": np.r_[rng.normal(10, 2, benign_count), rng.normal(30, 4, count - benign_count)],
            "spkts": np.r_[rng.normal(3, 1, benign_count), rng.normal(15, 3, count - benign_count)],
            "proto": ["tcp", "udp", "tcp"] * (count // 3) + ["udp"] * (count % 3),
            "id": [f"{prefix}-{index}" for index in range(count)],
            "attack_cat": ["Normal"] * benign_count + ["DoS"] * (count - benign_count),
            "label": labels,
        })

    training_frame = make_frame(240, 120, "train")
    ambiguous_duplicate = training_frame.iloc[[0]].copy()
    ambiguous_duplicate["id"] = "train-conflicting-label-duplicate"
    ambiguous_duplicate["label"] = "1"
    ambiguous_duplicate["attack_cat"] = "DoS"
    training_frame = pd.concat([training_frame, ambiguous_duplicate], ignore_index=True)
    training_frame.to_csv(training_file, index=False)
    make_frame(80, 40, "test").to_csv(test_file, index=False)
    decisions.write_text(json.dumps({
        "id": {"decision": "exclude", "reason": "Unique row identifier."},
        "attack_cat": {"decision": "exclude", "reason": "Alternative attack-category label; excluded from binary prediction features."},
    }), encoding="utf-8")

    result = run_recorded_experiment(
        training_file,
        target_column="label",
        benign_label="0",
        decisions_path=decisions,
        provenance={
            "dataset_name": "UNSW-NB15",
            "dataset_version": "official-train-test-partitions",
            "source_url": "https://research.unsw.edu.au/projects/unsw-nb15-dataset",
            "licence": "Academic research use; cite the UNSW-NB15 authors.",
            "download_date": "2026-12-07",
        },
        output_dir=output,
        random_state=19,
        n_estimators=10,
        external_test_path=test_file,
    )

    saved = result["summary"]
    assert saved["split"]["official_test_partition_preserved"] is True
    assert saved["split"]["row_counts"]["test"] == 80
    assert saved["external_test_dataset_inspection"]["row_count"] == 80
    assert saved["dataset_provenance"]["external_test_sha256"]
    assert saved["leakage_audit"]["cross_split_feature_duplicates"]["duplicate_groups_spanning_splits"] == 0
    assert saved["split"]["conflicting_label_feature_groups"]["training"]["groups"] == 1
    assert saved["split"]["conflicting_label_feature_groups"]["training"]["rows"] == 2
    assert saved["feature_review"]["excluded_columns"] == ["attack_cat", "id"]
