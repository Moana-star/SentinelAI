import numpy as np
import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from sentinelai_ml.explainability import explain_pipeline_predictions


shap = pytest.importorskip("shap")


@pytest.mark.parametrize(
    "classifier",
    [
        RandomForestClassifier(n_estimators=12, random_state=7),
        DecisionTreeClassifier(random_state=7),
        LogisticRegression(max_iter=500),
    ],
)
def test_binary_shap_explanations_return_per_record_and_global_features(classifier):
    rng = np.random.default_rng(7)
    count = 120
    features = pd.DataFrame({
        "duration": np.r_[rng.normal(10, 1, 60), rng.normal(30, 2, 60)],
        "protocol": ["tcp", "udp"] * 60,
    })
    labels = np.array(["BENIGN"] * 60 + ["DoS"] * 60)
    preprocessor = ColumnTransformer([
        ("numeric", Pipeline([
            ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scaler", StandardScaler()),
        ]), ["duration"]),
        ("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
            ("one_hot", OneHotEncoder(handle_unknown="ignore")),
        ]), ["protocol"]),
    ])
    pipeline = Pipeline([
        ("preprocessing", preprocessor),
        ("classifier", classifier),
    ])
    pipeline.fit(features.iloc[:90], labels[:90])

    samples = features.iloc[90:94].reset_index(drop=True)
    targets = ["DoS"] * len(samples)
    result = explain_pipeline_predictions(
        pipeline,
        features.iloc[:90],
        samples,
        target_classes=targets,
        top_k=3,
    )

    assert result["explained_records"] == len(samples)
    assert result["method"] in {"TreeExplainer", "LinearExplainer"}
    assert len(result["global_top_features"]) == 3
    assert all(record["explained_class"] == "DoS" for record in result["records"])
    assert all(len(record["top_features"]) == 3 for record in result["records"])
    assert all(
        np.isfinite(item["shap_value"])
        for record in result["records"]
        for item in record["top_features"]
    )


def test_multiclass_shap_selects_each_requested_predicted_class():
    rng = np.random.default_rng(11)
    count_per_class = 45
    features = pd.DataFrame({
        "duration": np.r_[
            rng.normal(10, 1, count_per_class),
            rng.normal(30, 1, count_per_class),
            rng.normal(50, 1, count_per_class),
        ],
        "protocol": ["tcp", "udp", "tcp"] * count_per_class,
    })
    labels = np.array(
        ["BENIGN"] * count_per_class
        + ["DoS"] * count_per_class
        + ["PortScan"] * count_per_class
    )
    preprocessor = ColumnTransformer([
        ("numeric", Pipeline([
            ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scaler", StandardScaler()),
        ]), ["duration"]),
        ("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
            ("one_hot", OneHotEncoder(handle_unknown="ignore")),
        ]), ["protocol"]),
    ])
    pipeline = Pipeline([
        ("preprocessing", preprocessor),
        ("classifier", RandomForestClassifier(n_estimators=12, random_state=11)),
    ])
    pipeline.fit(features.iloc[:105], labels[:105])

    samples = features.iloc[105:111].reset_index(drop=True)
    targets = ["DoS", "DoS", "PortScan", "PortScan", "BENIGN", "BENIGN"]
    result = explain_pipeline_predictions(
        pipeline,
        features.iloc[:105],
        samples,
        target_classes=targets,
        top_k=2,
    )

    assert [item["explained_class"] for item in result["records"]] == targets
    assert len(result["global_top_features"]) == 2
