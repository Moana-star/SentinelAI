"""Categorical and nonlinear feature-relationship diagnostics.

These statistics identify potentially redundant predictors; they do not establish
causal relationships or prove target leakage. The target is excluded by design.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.feature_selection import mutual_info_regression

from sentinelai_ml.dataset import DatasetValidationError


def _is_categorical(series: pd.Series) -> bool:
    return (
        pd.api.types.is_object_dtype(series)
        or isinstance(series.dtype, pd.CategoricalDtype)
        or pd.api.types.is_bool_dtype(series)
        or pd.api.types.is_string_dtype(series)
    )


def _cramers_v(left: pd.Series, right: pd.Series) -> float:
    table = pd.crosstab(left.astype("string").fillna("<MISSING>"),
                        right.astype("string").fillna("<MISSING>"))
    if min(table.shape) < 2 or table.to_numpy().sum() == 0:
        return 0.0
    chi2 = chi2_contingency(table, correction=False)[0]
    n = float(table.to_numpy().sum())
    phi2 = chi2 / n
    rows, cols = table.shape
    if n <= 1:
        return 0.0
    # Bias-corrected Cramer's V (Bergsma, 2013).
    phi2_corr = max(0.0, phi2 - ((cols - 1) * (rows - 1)) / (n - 1))
    rows_corr = rows - ((rows - 1) ** 2) / (n - 1)
    cols_corr = cols - ((cols - 1) ** 2) / (n - 1)
    denominator = min(cols_corr - 1, rows_corr - 1)
    return float(np.sqrt(phi2_corr / denominator)) if denominator > 0 else 0.0


def _correlation_ratio(categories: pd.Series, values: pd.Series) -> float:
    grouped = values.groupby(categories, dropna=False)
    overall = float(values.mean())
    numerator = sum(len(group) * (float(group.mean()) - overall) ** 2
                    for _, group in grouped)
    denominator = float(((values - overall) ** 2).sum())
    return float(np.sqrt(numerator / denominator)) if denominator > 0 else 0.0


def audit_feature_relationships(
    data: pd.DataFrame,
    *,
    target_column: str,
    max_features: int = 40,
    max_rows: int = 10000,
    random_state: int = 42,
    strong_association_threshold: float = 0.85,
) -> dict[str, Any]:
    """Rank pairwise categorical/nonlinear associations without using the target."""
    if not isinstance(data, pd.DataFrame) or data.empty:
        raise DatasetValidationError("A non-empty pandas DataFrame is required.")
    if data.columns.has_duplicates or target_column not in data.columns:
        raise DatasetValidationError("Dataset columns must be unique and target must exist.")
    if max_features < 2 or max_rows < 100:
        raise DatasetValidationError("max_features must be >= 2 and max_rows must be >= 100.")
    if not 0 < strong_association_threshold <= 1:
        raise DatasetValidationError("strong_association_threshold must be in (0, 1].")

    features = [column for column in data.columns if column != target_column]
    if len(features) < 2:
        raise DatasetValidationError("At least two non-target feature columns are required.")
    if len(features) > max_features:
        raise DatasetValidationError(
            f"Found {len(features)} features; maximum is {max_features}. Select a reviewed subset."
        )

    frame = data.loc[:, features].copy()
    sampled = len(frame) > max_rows
    if sampled:
        frame = frame.sample(n=max_rows, random_state=random_state).sort_index()

    prepared: dict[str, pd.Series] = {}
    kinds: dict[str, str] = {}
    excluded: list[dict[str, str]] = []
    for column in features:
        series = frame[column]
        if _is_categorical(series):
            cardinality = int(series.nunique(dropna=True))
            if cardinality > min(1000, max(100, int(len(frame) * 0.5))):
                excluded.append({"column": column, "reason": "high_cardinality_identifier_or_text"})
                continue
            prepared[column] = series.astype("string").fillna("<MISSING>")
            kinds[column] = "categorical"
        else:
            numeric = pd.to_numeric(series, errors="coerce")
            if numeric.notna().sum() < max(30, int(len(frame) * 0.5)):
                excluded.append({"column": column, "reason": "insufficient_numeric_values"})
                continue
            median = float(numeric.median())
            prepared[column] = numeric.fillna(median).astype(float)
            kinds[column] = "numeric"

    results: list[dict[str, Any]] = []
    for left_name, right_name in combinations(prepared, 2):
        left, right = prepared[left_name], prepared[right_name]
        left_kind, right_kind = kinds[left_name], kinds[right_name]
        if left_kind == right_kind == "categorical":
            score = _cramers_v(left, right)
            metric = "bias_corrected_cramers_v"
            interpretation = "categorical_association"
        elif left_kind != right_kind:
            categories, values = (left, right) if left_kind == "categorical" else (right, left)
            score = _correlation_ratio(categories, values)
            metric = "correlation_ratio_eta"
            interpretation = "categorical_numeric_association"
        else:
            # Mutual information detects nonlinear dependence, including non-monotonic
            # relationships that Pearson/Spearman correlation can miss.
            score = float(mutual_info_regression(
                left.to_numpy().reshape(-1, 1), right.to_numpy(),
                random_state=random_state,
            )[0])
            metric = "mutual_information_nats"
            interpretation = "nonlinear_numeric_dependence"

        results.append({
            "feature_a": left_name,
            "feature_b": right_name,
            "feature_a_type": left_kind,
            "feature_b_type": right_kind,
            "metric": metric,
            "score": round(float(score), 6),
            # Cramer's V and eta are bounded [0, 1]; mutual information is
            # unbounded and must not share the same fixed threshold.
            "strong_association": (
                bool(score >= strong_association_threshold)
                if metric != "mutual_information_nats" else None
            ),
            "interpretation": interpretation,
        })

    results.sort(key=lambda item: item["score"], reverse=True)
    return {
        "row_count_analyzed": int(len(frame)),
        "row_count_original": int(len(data)),
        "sampled": sampled,
        "sample_random_state": random_state if sampled else None,
        "target_excluded": target_column,
        "feature_count_requested": len(features),
        "feature_count_analyzed": len(prepared),
        "excluded_features": excluded,
        "strong_association_threshold": strong_association_threshold,
        "threshold_applies_to": ["bias_corrected_cramers_v", "correlation_ratio_eta"],
        "pair_count": len(results),
        "top_relationships": results[:100],
        "strong_associations": [item for item in results if item["strong_association"] is True],
        "limitations": [
            "Association is not proof of leakage, causality or feature redundancy.",
            "Mutual information is reported in nats and is sample-size/distribution dependent.",
            "High-cardinality columns are excluded to reduce identifier and text artefacts.",
            "The target is excluded; target leakage needs a separate provenance and temporal review.",
            "Review domain meaning, feature provenance and split boundaries before removing predictors.",
        ],
    }
