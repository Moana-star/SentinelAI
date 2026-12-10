"""Leakage-conscious baseline model experiments for SentinelAI.

All learned preprocessing is fitted inside a scikit-learn Pipeline using only
training rows. Candidate selection uses validation macro-F1; the final test
split is evaluated only for the selected candidate.
"""

from __future__ import annotations

from time import perf_counter
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    average_precision_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, LabelEncoder
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from sentinelai_ml.dataset import DatasetValidationError


def _validate_inputs(
    features: pd.DataFrame,
    labels: Any,
    split: dict[str, Any],
    excluded_columns: tuple[str, ...],
) -> tuple[pd.DataFrame, pd.Series, dict[str, np.ndarray]]:
    if not isinstance(features, pd.DataFrame):
        raise DatasetValidationError("Features must be supplied as a pandas DataFrame.")
    if features.empty or len(features.columns) == 0:
        raise DatasetValidationError("At least one feature column is required.")
    if features.columns.has_duplicates:
        raise DatasetValidationError("Feature column names must be unique.")
    if len(features) != len(labels):
        raise DatasetValidationError("Feature rows and target labels must have equal length.")

    target = pd.Series(labels).reset_index(drop=True)
    if target.isna().any():
        raise DatasetValidationError("Target labels contain missing values.")
    target = target.astype(str).str.strip()
    if target.eq("").any():
        raise DatasetValidationError("Target labels contain blank values.")
    if target.nunique() < 2:
        raise DatasetValidationError("At least two target classes are required.")

    missing_exclusions = sorted(set(excluded_columns) - set(features.columns))
    if missing_exclusions:
        raise DatasetValidationError(
            "Excluded feature columns were not found: " + ", ".join(missing_exclusions)
        )
    selected = features.drop(columns=list(excluded_columns)).copy()
    if selected.empty:
        raise DatasetValidationError("No feature columns remain after exclusions.")

    required_splits = ("train", "validation", "test")
    if any(name not in split for name in required_splits):
        raise DatasetValidationError("Split metadata must contain train, validation and test indices.")

    indices: dict[str, np.ndarray] = {}
    for name in required_splits:
        raw = np.asarray(split[name])
        if raw.ndim != 1 or not np.issubdtype(raw.dtype, np.integer):
            raise DatasetValidationError(f"{name} indices must be a one-dimensional integer array.")
        if len(raw) == 0:
            raise DatasetValidationError(f"The {name} split is empty.")
        if np.any(raw < 0) or np.any(raw >= len(selected)):
            raise DatasetValidationError(f"{name} indices are outside the feature rows.")
        if len(np.unique(raw)) != len(raw):
            raise DatasetValidationError(f"{name} indices contain duplicates.")
        indices[name] = raw.astype(int)

    combined = np.concatenate([indices[name] for name in required_splits])
    if len(combined) != len(selected) or len(np.unique(combined)) != len(selected):
        raise DatasetValidationError("Splits must be disjoint and cover every input row exactly once.")

    return selected.reset_index(drop=True), target, indices


def _build_preprocessor(features: pd.DataFrame) -> ColumnTransformer:
    numeric_columns = features.select_dtypes(include=["number"]).columns.tolist()
    categorical_columns = [
        column for column in features.columns if column not in numeric_columns
    ]

    transformers = []
    if numeric_columns:
        numeric_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
                ("scaler", StandardScaler()),
            ]
        )
        transformers.append(("numeric", numeric_pipeline, numeric_columns))

    if categorical_columns:
        categorical_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
                ("one_hot", OneHotEncoder(handle_unknown="ignore")),
            ]
        )
        transformers.append(("categorical", categorical_pipeline, categorical_columns))

    return ColumnTransformer(transformers=transformers, remainder="drop")


class EncodedXGBoostClassifier(ClassifierMixin, BaseEstimator):
    """XGBoost adapter that preserves string class labels for sklearn/SHAP."""

    def __init__(self, random_state: int = 42, n_estimators: int = 150):
        self.random_state = random_state
        self.n_estimators = n_estimators

    def fit(self, X, y):
        try:
            from xgboost import XGBClassifier
        except ImportError as exc:
            raise DatasetValidationError("Install the optional boosting extra to use XGBoost.") from exc
        self.label_encoder_ = LabelEncoder()
        encoded = self.label_encoder_.fit_transform(np.asarray(y).astype(str))
        class_count = len(self.label_encoder_.classes_)
        options = {
            "n_estimators": self.n_estimators,
            "max_depth": 6,
            "learning_rate": 0.08,
            "subsample": 0.9,
            "colsample_bytree": 0.9,
            "reg_lambda": 1.0,
            "random_state": self.random_state,
            "n_jobs": -1,
            "tree_method": "hist",
            "objective": "binary:logistic" if class_count == 2 else "multi:softprob",
            "eval_metric": "logloss" if class_count == 2 else "mlogloss",
        }
        if class_count > 2:
            options["num_class"] = class_count
        self.estimator_ = XGBClassifier(**options)
        self.estimator_.fit(X, encoded)
        self.classes_ = self.label_encoder_.classes_
        return self

    def predict(self, X):
        encoded = self.estimator_.predict(X).astype(int)
        return self.label_encoder_.inverse_transform(encoded)

    def predict_proba(self, X):
        return self.estimator_.predict_proba(X)

    def __call__(self, X):
        return self.predict_proba(X)


def _build_candidates(random_state: int, n_estimators: int, class_count: int) -> dict[str, Any]:
    if n_estimators < 10:
        raise DatasetValidationError("Random forest n_estimators must be at least 10.")

    candidates = {
        "logistic_regression": LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=random_state,
        ),
        "decision_tree": DecisionTreeClassifier(
            class_weight="balanced",
            random_state=random_state,
            min_samples_leaf=2,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=n_estimators,
            class_weight="balanced_subsample",
            random_state=random_state,
            n_jobs=-1,
            min_samples_leaf=2,
        ),
    }
    try:
        import xgboost  # noqa: F401
    except ImportError:
        pass
    else:
        candidates["xgboost"] = EncodedXGBoostClassifier(
            random_state=random_state, n_estimators=n_estimators
        )
    return candidates


def _metrics(
    y_true: pd.Series,
    y_pred: np.ndarray,
    classes: list[str],
    benign_label: str,
    probabilities: np.ndarray | None = None,
) -> dict[str, Any]:
    y_true_text = y_true.astype(str).to_numpy()
    y_pred_text = np.asarray(y_pred).astype(str)
    matrix = confusion_matrix(y_true_text, y_pred_text, labels=classes)
    report = classification_report(
        y_true_text,
        y_pred_text,
        labels=classes,
        output_dict=True,
        zero_division=0,
    )

    benign_mask = y_true_text == benign_label
    benign_count = int(benign_mask.sum())
    false_alerts = int(np.sum(y_pred_text[benign_mask] != benign_label))
    benign_fpr = false_alerts / benign_count if benign_count else None

    roc_auc = None
    pr_auc = None
    if probabilities is not None:
        try:
            if len(classes) == 2:
                positive_index = 1
                binary_truth = (y_true_text == classes[positive_index]).astype(int)
                roc_auc = float(roc_auc_score(binary_truth, probabilities[:, positive_index]))
                pr_auc = float(average_precision_score(binary_truth, probabilities[:, positive_index]))
            else:
                from sklearn.preprocessing import label_binarize
                binary_truth = label_binarize(y_true_text, classes=classes)
                roc_auc = float(roc_auc_score(
                    y_true_text, probabilities, labels=classes,
                    multi_class="ovr", average="macro"
                ))
                pr_auc = float(average_precision_score(binary_truth, probabilities, average="macro"))
        except ValueError:
            # Some small splits may not contain every class; leave AUC unavailable.
            roc_auc = None
            pr_auc = None

    return {
        "accuracy": float(accuracy_score(y_true_text, y_pred_text)),
        "roc_auc_ovr_macro": roc_auc,
        "pr_auc_macro": pr_auc,
        "precision_macro": float(precision_score(y_true_text, y_pred_text, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true_text, y_pred_text, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true_text, y_pred_text, average="macro", zero_division=0)),
        "benign_label": benign_label,
        "benign_rows": benign_count,
        "false_alerts_on_benign": false_alerts,
        "benign_false_positive_rate": float(benign_fpr) if benign_fpr is not None else None,
        "false_alerts_per_10000_benign": (
            float(false_alerts / benign_count * 10000) if benign_count else None
        ),
        "class_labels": classes,
        "confusion_matrix": matrix.astype(int).tolist(),
        "per_class": {
            label: {
                "precision": float(report[label]["precision"]),
                "recall": float(report[label]["recall"]),
                "f1_score": float(report[label]["f1-score"]),
                "support": int(report[label]["support"]),
            }
            for label in classes
        },
    }


def _binary_alert_metrics(
    y_true: pd.Series,
    attack_scores: np.ndarray,
    threshold: float,
    benign_label: str,
) -> dict[str, Any]:
    actual_attack = y_true.astype(str).to_numpy() != benign_label
    predicted_attack = np.asarray(attack_scores) >= threshold
    benign_mask = ~actual_attack
    benign_count = int(benign_mask.sum())
    false_alerts = int(np.sum(predicted_attack & benign_mask))
    true_positives = int(np.sum(predicted_attack & actual_attack))
    attack_count = int(actual_attack.sum())
    precision = true_positives / int(predicted_attack.sum()) if predicted_attack.any() else 0.0
    recall = true_positives / attack_count if attack_count else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    fpr = false_alerts / benign_count if benign_count else None
    return {
        "threshold": float(threshold),
        "attack_precision": float(precision),
        "attack_recall": float(recall),
        "attack_f1": float(f1),
        "benign_rows": benign_count,
        "false_alerts_on_benign": false_alerts,
        "benign_false_positive_rate": float(fpr) if fpr is not None else None,
        "false_alerts_per_10000_benign": (
            float(false_alerts / benign_count * 10000) if benign_count else None
        ),
    }


def _select_validation_threshold(
    y_true: pd.Series,
    probabilities: np.ndarray,
    model_classes: np.ndarray,
    benign_label: str,
    max_benign_fpr: float,
) -> tuple[float, dict[str, Any]]:
    if not 0.0 <= max_benign_fpr <= 1.0:
        raise DatasetValidationError("max_benign_fpr must be between 0 and 1.")

    class_names = np.asarray(model_classes).astype(str)
    benign_positions = np.flatnonzero(class_names == benign_label)
    if len(benign_positions) != 1:
        raise DatasetValidationError("The fitted model does not expose the requested benign class.")

    attack_scores = 1.0 - probabilities[:, int(benign_positions[0])]
    # Include a no-alert threshold so a requested FPR cap is always attainable.
    candidates = np.concatenate(
        ([np.nextafter(float(np.max(attack_scores)), np.inf)], np.unique(attack_scores))
    )
    feasible = []
    for threshold in candidates:
        metrics = _binary_alert_metrics(y_true, attack_scores, float(threshold), benign_label)
        fpr = metrics["benign_false_positive_rate"]
        if fpr is not None and fpr <= max_benign_fpr:
            feasible.append((metrics["attack_recall"], metrics["attack_precision"], -float(threshold), float(threshold), metrics))

    if not feasible:
        raise DatasetValidationError("Could not find a validation threshold within the requested false-positive-rate limit.")

    # Maximise attack recall under the false-alert constraint; deterministic tie-breaks.
    best = max(feasible, key=lambda item: (item[0], item[1], item[2]))
    return best[3], best[4]


def run_baseline_experiment(
    features: pd.DataFrame,
    labels: Any,
    split: dict[str, Any],
    *,
    benign_label: str = "BENIGN",
    excluded_columns: tuple[str, ...] = (),
    random_state: int = 42,
    n_estimators: int = 150,
    max_benign_fpr: float = 0.01,
) -> dict[str, Any]:
    """Fit baseline candidates, select on validation macro-F1, test once.

    The caller must review dataset-specific identifier, timestamp, duplicate,
    capture-group and target-proxy columns and pass appropriate exclusions.
    This function does not establish that the split is free of those risks.
    """
    selected, target, indices = _validate_inputs(
        features, labels, split, excluded_columns
    )
    classes = sorted(target.astype(str).unique().tolist())
    if benign_label not in classes:
        raise DatasetValidationError(
            f"Benign label '{benign_label}' was not found in the target classes."
        )

    # Infinite numeric values are converted to missing values in this copy only.
    numeric_columns = selected.select_dtypes(include=["number"]).columns
    if len(numeric_columns):
        selected.loc[:, numeric_columns] = selected.loc[:, numeric_columns].replace(
            [np.inf, -np.inf], np.nan
        )

    X_train = selected.iloc[indices["train"]]
    y_train = target.iloc[indices["train"]]
    X_validation = selected.iloc[indices["validation"]]
    y_validation = target.iloc[indices["validation"]]
    X_test = selected.iloc[indices["test"]]
    y_test = target.iloc[indices["test"]]

    candidates = _build_candidates(random_state, n_estimators, len(classes))
    validation_results: dict[str, Any] = {}
    fitted_models: dict[str, Any] = {}

    for name, estimator in candidates.items():
        pipeline = Pipeline(
            steps=[
                ("preprocessing", _build_preprocessor(X_train)),
                ("classifier", estimator),
            ]
        )
        fit_started = perf_counter()
        pipeline.fit(X_train, y_train)
        fit_seconds = perf_counter() - fit_started

        prediction_started = perf_counter()
        validation_probabilities = pipeline.predict_proba(X_validation)
        model_classes = pipeline.named_steps["classifier"].classes_
        validation_predictions = model_classes[np.argmax(validation_probabilities, axis=1)]
        prediction_seconds = perf_counter() - prediction_started

        metrics = _metrics(
            y_validation, validation_predictions, classes, benign_label,
            probabilities=validation_probabilities,
        )
        metrics["fit_seconds"] = float(fit_seconds)
        metrics["prediction_seconds"] = float(prediction_seconds)
        metrics["prediction_seconds_per_row"] = float(
            prediction_seconds / len(X_validation)
        )
        metrics["prediction_rows_per_second"] = float(
            len(X_validation) / prediction_seconds
        ) if prediction_seconds > 0 else None
        validation_results[name] = metrics
        fitted_models[name] = pipeline

    # Deterministic tie-breaking: candidate names are sorted alphabetically.
    selected_name = sorted(
        validation_results,
        key=lambda name: (-validation_results[name]["f1_macro"], name),
    )[0]
    selected_model = fitted_models[selected_name]

    # Choose an operational binary alert threshold using validation rows only.
    validation_started = perf_counter()
    selected_validation_probabilities = selected_model.predict_proba(X_validation)
    validation_threshold, validation_alert_metrics = _select_validation_threshold(
        y_validation,
        selected_validation_probabilities,
        selected_model.named_steps["classifier"].classes_,
        benign_label,
        max_benign_fpr,
    )
    validation_threshold_seconds = perf_counter() - validation_started

    # The final test data is touched only after candidate and threshold selection.
    test_started = perf_counter()
    test_probabilities = selected_model.predict_proba(X_test)
    test_prediction_seconds = perf_counter() - test_started
    model_classes = selected_model.named_steps["classifier"].classes_
    test_predictions = model_classes[np.argmax(test_probabilities, axis=1)]
    test_results = _metrics(
        y_test, test_predictions, classes, benign_label,
        probabilities=test_probabilities,
    )
    test_attack_scores = 1.0 - test_probabilities[:, int(np.flatnonzero(np.asarray(model_classes).astype(str) == benign_label)[0])]
    test_results["binary_alert_metrics"] = _binary_alert_metrics(
        y_test, test_attack_scores, validation_threshold, benign_label
    )
    test_fpr = test_results["binary_alert_metrics"]["benign_false_positive_rate"]
    validation_fpr = validation_alert_metrics["benign_false_positive_rate"]
    fpr_delta = (
        float(test_fpr - validation_fpr)
        if test_fpr is not None and validation_fpr is not None else None
    )
    test_results["threshold_transfer_assessment"] = {
        "validation_fpr_cap": float(max_benign_fpr),
        "validation_fpr": float(validation_fpr) if validation_fpr is not None else None,
        "external_test_fpr": float(test_fpr) if test_fpr is not None else None,
        "external_test_fpr_delta": fpr_delta,
        "external_test_fpr_cap_met": (
            bool(test_fpr <= max_benign_fpr) if test_fpr is not None else None
        ),
        "status": (
            "external_test_unavailable" if test_fpr is None
            else "target_met" if test_fpr <= max_benign_fpr
            else "target_not_met"
        ),
        "interpretation": (
            "The validation-selected threshold exceeded the requested benign false-positive-rate cap on the untouched test set. "
            "Do not retune against this test set; investigate dataset shift, calibration and threshold stability using a new validation set."
            if test_fpr is not None and test_fpr > max_benign_fpr
            else "The untouched test set met the requested benign false-positive-rate cap; this single benchmark does not establish production performance."
            if test_fpr is not None
            else "The external test set contains no benign examples, so false-positive transfer could not be assessed."
        ),
    }
    test_results["prediction_seconds"] = float(test_prediction_seconds)
    test_results["prediction_seconds_per_row"] = float(
        test_prediction_seconds / len(X_test)
    )
    test_results["prediction_rows_per_second"] = float(
        len(X_test) / test_prediction_seconds
    ) if test_prediction_seconds > 0 else None

    summary = {
        "experiment": "sentinelai_baseline_v1",
        "selection_metric": "validation_macro_f1",
        "selected_model": selected_name,
        "random_state": int(random_state),
        "n_estimators": int(n_estimators),
        "available_candidates": sorted(candidates),
        "threshold_selection": {
            "method": "maximum validation attack recall subject to a benign false-positive-rate cap",
            "max_benign_fpr": float(max_benign_fpr),
            "selected_threshold": float(validation_threshold),
            "validation_metrics": validation_alert_metrics,
            "validation_threshold_selection_seconds": float(validation_threshold_seconds),
        },
        "feature_columns": selected.columns.tolist(),
        "excluded_columns": list(excluded_columns),
        "split_row_counts": {
            name: int(len(indices[name])) for name in ("train", "validation", "test")
        },
        "validation_results": validation_results,
        "final_test_results": test_results,
        "limitations": [
            "No dataset-specific duplicate, capture-group or temporal leakage audit is performed here.",
            "Excluded identifier and target-proxy columns must be reviewed for the selected dataset.",
            "Preprocessing is fitted within each training-only pipeline.",
            "Validation macro-F1 selects the candidate; the test split is not used for selection.",
            "Timing is measured on this run and is not a controlled deployment benchmark.",
            "The binary alert threshold is selected on validation data only and is not probability-calibrated.",
            "The requested benign false-positive-rate cap is a research setting and must be justified and reported.",
        ],
    }

    return {
        "model": selected_model,
        "summary": summary,
    }
