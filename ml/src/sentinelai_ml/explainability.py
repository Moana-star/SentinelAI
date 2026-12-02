"""SHAP explanations for fitted SentinelAI sklearn pipelines.

SHAP is imported lazily so data inspection and baseline unit tests do not
require the optional explanation dependency.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from sentinelai_ml.dataset import DatasetValidationError


def explain_pipeline_predictions(
    pipeline: Any,
    background: pd.DataFrame,
    samples: pd.DataFrame,
    *,
    target_classes: list[str] | None = None,
    top_k: int = 5,
    max_background_rows: int = 100,
) -> dict[str, Any]:
    """Explain each supplied prediction and calculate mean absolute SHAP values.

    Explanations refer to the fitted classifier's output and are not causal
    explanations. The caller is responsible for supplying a training-only
    background set and a bounded set of rows to explain.
    """
    if not isinstance(background, pd.DataFrame) or background.empty:
        raise DatasetValidationError("A non-empty training-only SHAP background is required.")
    if not isinstance(samples, pd.DataFrame) or samples.empty:
        raise DatasetValidationError("At least one prediction row is required for SHAP.")
    if top_k < 1 or max_background_rows < 1:
        raise DatasetValidationError("SHAP row and feature limits must be positive.")

    try:
        import shap
    except ImportError as exc:
        raise DatasetValidationError(
            "SHAP is not installed. Install the optional ML explanation dependencies with: pip install -e \"ml[explain]\"."
        ) from exc

    try:
        preprocessor = pipeline.named_steps["preprocessing"]
        classifier = pipeline.named_steps["classifier"]
        background_transformed = preprocessor.transform(
            background.head(max_background_rows)
        )
        samples_transformed = preprocessor.transform(samples)
        from scipy import sparse
        if sparse.issparse(background_transformed):
            background_transformed = background_transformed.toarray()
        if sparse.issparse(samples_transformed):
            samples_transformed = samples_transformed.toarray()
        feature_names = [str(name) for name in preprocessor.get_feature_names_out()]
        class_names = [str(name) for name in classifier.classes_]

        explainer = shap.Explainer(
            classifier,
            background_transformed,
            feature_names=feature_names,
        )
        explanation = explainer(samples_transformed)
        values = np.asarray(explanation.values, dtype=float)
        predictions = (
            np.asarray(target_classes, dtype=str)
            if target_classes is not None
            else classifier.predict(samples_transformed).astype(str)
        )
        if len(predictions) != len(samples) or any(
            value not in class_names for value in predictions
        ):
            raise DatasetValidationError(
                "Requested SHAP target classes do not match the explained rows or fitted model."
            )

        if values.ndim == 2:
            # SHAP's binary classifier output commonly represents class index 1.
            if len(class_names) != 2 or values.shape != (len(samples), len(feature_names)):
                raise DatasetValidationError("Unexpected SHAP output dimensions for this classifier.")
            values_by_row = [
                values[index] if predictions[index] == class_names[1] else -values[index]
                for index in range(len(samples))
            ]
        elif values.ndim == 3:
            if values.shape == (len(samples), len(feature_names), len(class_names)):
                values_by_row = [
                    values[index, :, class_names.index(predictions[index])]
                    for index in range(len(samples))
                ]
            elif values.shape == (len(class_names), len(samples), len(feature_names)):
                values_by_row = [
                    values[class_names.index(predictions[index]), index, :]
                    for index in range(len(samples))
                ]
            else:
                raise DatasetValidationError("Unexpected multi-class SHAP output dimensions.")
        else:
            raise DatasetValidationError("SHAP returned an unsupported output shape.")

        per_record = []
        all_abs_values = []
        for prediction, row_values in zip(predictions, values_by_row):
            row_values = np.asarray(row_values, dtype=float).reshape(-1)
            if len(row_values) != len(feature_names) or not np.isfinite(row_values).all():
                raise DatasetValidationError("SHAP returned invalid feature contributions.")
            all_abs_values.append(np.abs(row_values))
            order = np.argsort(np.abs(row_values))[::-1][:top_k]
            per_record.append({
                "method": type(explainer).__name__,
                "explained_class": str(prediction),
                "top_features": [
                    {
                        "feature": feature_names[int(index)],
                        "shap_value": float(row_values[int(index)]),
                    }
                    for index in order
                ],
                "interpretation": (
                    "Signed SHAP contributions describe this fitted model's output; "
                    "they are not causal evidence or proof of malicious activity."
                ),
            })

        mean_absolute = np.mean(np.vstack(all_abs_values), axis=0)
        global_order = np.argsort(mean_absolute)[::-1][:top_k]
        return {
            "method": type(explainer).__name__,
            "explained_records": len(per_record),
            "global_top_features": [
                {
                    "feature": feature_names[int(index)],
                    "mean_absolute_shap": float(mean_absolute[int(index)]),
                }
                for index in global_order
            ],
            "records": per_record,
            "background_rows": min(len(background), max_background_rows),
            "limitations": [
                "Explanations describe the fitted model, not causal relationships.",
                "The background data must come only from the training partition.",
                "Feature attributions can be affected by correlated and one-hot encoded features.",
            ],
        }
    except DatasetValidationError:
        raise
    except Exception as exc:
        raise DatasetValidationError(
            f"SHAP explanation failed safely: {type(exc).__name__}: {str(exc)[:300]}"
        ) from exc
