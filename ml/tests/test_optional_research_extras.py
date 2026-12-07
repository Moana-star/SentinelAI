import json

import numpy as np
import pandas as pd
import pytest

from sentinelai_ml.runner import run_recorded_experiment
from sentinelai_ml.splitting import create_stratified_split
from sentinelai_ml.experiments import run_baseline_experiment


def _small_data():
    rng = np.random.default_rng(2026)
    labels = np.array(["BENIGN"] * 90 + ["DDoS"] * 60)
    frame = pd.DataFrame({
        "duration": np.r_[rng.normal(8, 2, 90), rng.normal(24, 5, 60)],
        "packets": np.r_[rng.normal(3, 1, 90), rng.normal(12, 3, 60)],
        "protocol": ["tcp", "udp", "tcp"] * 50,
        "rate": np.r_[rng.normal(1, .2, 90), rng.normal(4, .7, 60)],
    })
    return frame, labels


def test_optional_xgboost_candidate_is_included_when_installed():
    pytest.importorskip("xgboost")
    features, labels = _small_data()
    split = create_stratified_split(labels, random_state=19)
    result = run_baseline_experiment(
        features, labels, split, benign_label="BENIGN", n_estimators=10
    )
    assert "xgboost" in result["summary"]["available_candidates"]
    assert result["summary"]["final_test_results"]["confusion_matrix"]


def test_optional_shap_recorded_experiment_writes_bounded_explanations(tmp_path):
    pytest.importorskip("shap")
    features, labels = _small_data()
    source = tmp_path / "flows.csv"
    frame = features.copy()
    frame["Label"] = labels
    frame.to_csv(source, index=False)
    decisions = tmp_path / "decisions.json"
    decisions.write_text(json.dumps({}), encoding="utf-8")

    result = run_recorded_experiment(
        source,
        target_column="Label",
        benign_label="BENIGN",
        decisions_path=decisions,
        provenance={
            "dataset_name": "SentinelAI test fixture",
            "dataset_version": "unit-test-v1",
            "source_url": "https://example.invalid/dataset",
            "licence": "test fixture only",
            "download_date": "2026-12-07",
        },
        output_dir=tmp_path / "artifacts",
        random_state=19,
        n_estimators=10,
        explain=True,
        max_explanation_rows=5,
    )
    explanation = result["summary"]["explainability"]
    assert explanation["explained_records"] == 5
    assert explanation["records"]
    assert (tmp_path / "artifacts" / result["summary"]["artifacts"]["summary_file"]).exists()
