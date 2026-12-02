"""Reproducible train/validation/test splitting for labelled datasets.

This module creates row-level stratified splits only. It does not claim to
prevent leakage caused by duplicate flows, related capture sessions, time,
or features that encode the target. Those risks require dataset-specific review.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from sentinelai_ml.dataset import DatasetValidationError


def create_stratified_split(
    labels: Any,
    *,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
    test_fraction: float = 0.15,
    random_state: int = 42,
) -> dict[str, Any]:
    """Return reproducible, disjoint row indices for three stratified splits.

    The returned indices refer to positions in the original input, not its
    pandas index labels. Each class must have at least three observations.
    """
    fractions = (train_fraction, validation_fraction, test_fraction)
    if any(not isinstance(value, (int, float)) for value in fractions):
        raise DatasetValidationError("Split fractions must be numeric.")
    if any(value <= 0 or value >= 1 for value in fractions):
        raise DatasetValidationError("Each split fraction must be between 0 and 1.")
    if not np.isclose(sum(fractions), 1.0, atol=1e-9):
        raise DatasetValidationError("Train, validation and test fractions must sum to 1.")

    target = pd.Series(labels).reset_index(drop=True)
    if target.empty:
        raise DatasetValidationError("Cannot split an empty target.")
    if target.isna().any():
        raise DatasetValidationError("Target labels contain missing values.")

    target = target.astype("string").str.strip()
    if target.eq("").any():
        raise DatasetValidationError("Target labels contain blank values.")

    class_counts = target.value_counts()
    if len(class_counts) < 2:
        raise DatasetValidationError("At least two target classes are required.")
    if int(class_counts.min()) < 3:
        raise DatasetValidationError(
            "Each class needs at least three rows for train/validation/test splitting."
        )

    row_indices = np.arange(len(target))
    try:
        train_validation_indices, test_indices = train_test_split(
            row_indices,
            test_size=test_fraction,
            random_state=random_state,
            stratify=target,
        )

        relative_validation_fraction = validation_fraction / (
            train_fraction + validation_fraction
        )
        train_indices, validation_indices = train_test_split(
            train_validation_indices,
            test_size=relative_validation_fraction,
            random_state=random_state,
            stratify=target.iloc[train_validation_indices],
        )
    except ValueError as exc:
        raise DatasetValidationError(
            "The requested stratified split is not possible for this dataset. "
            "Check the number of rows per class and the requested fractions."
        ) from exc

    result = {
        "train": np.sort(train_indices),
        "validation": np.sort(validation_indices),
        "test": np.sort(test_indices),
        "random_state": int(random_state),
        "fractions": {
            "train": float(train_fraction),
            "validation": float(validation_fraction),
            "test": float(test_fraction),
        },
        "row_counts": {
            "train": int(len(train_indices)),
            "validation": int(len(validation_indices)),
            "test": int(len(test_indices)),
            "total": int(len(target)),
        },
        "class_counts": {
            split_name: {
                str(label): int(count)
                for label, count in target.iloc[indices].value_counts().sort_index().items()
            }
            for split_name, indices in (
                ("train", train_indices),
                ("validation", validation_indices),
                ("test", test_indices),
            )
        },
        "method": "two-stage stratified random row split",
        "limitations": [
            "This is a row-level split, not a group-aware or time-aware split.",
            "Check duplicate and related network flows across splits before reporting results.",
            "Do not use the test split for model selection or threshold tuning.",
        ],
    }

    combined = np.concatenate(
        [result["train"], result["validation"], result["test"]]
    )
    if len(np.unique(combined)) != len(target) or not np.array_equal(
        np.sort(combined), row_indices
    ):
        raise RuntimeError("Internal split validation failed: indices are not disjoint and exhaustive.")

    return result
