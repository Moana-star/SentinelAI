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
    assert saved["execution_environment"]["python_version"]
    assert saved["execution_environment"]["logical_cpu_count"] >= 1
    resource = saved["experiment"]["resource_measurement"]
    assert resource["current_process_rss_after_test_bytes"] > 0
    selected = saved["experiment"]["selected_model"]
    assert saved["experiment"]["validation_results"][selected]["fit_rss_after_bytes"] > 0
    assert saved["experiment"]["final_test_results"]["prediction_rows_per_second"] > 0


def PathName(value):
    from pathlib import Path
    return Path(value).name
