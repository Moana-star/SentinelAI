"""Reproducible train/validation/test splitting for labelled datasets.

The default is a stratified row split. Research runs should pass feature-fingerprint
groups so identical model inputs cannot occur in more than one split.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from sentinelai_ml.dataset import DatasetValidationError


def create_stratified_split(
    labels: Any,
    *,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
    test_fraction: float = 0.15,
    random_state: int = 42,
    groups: Any | None = None,
) -> dict[str, Any]:
    """Return reproducible, disjoint row indices for three data splits.

    When groups are supplied, every member of a group is kept in one split.
    This is suitable for grouping identical feature fingerprints. It does not
    establish capture/session independence unless those are the supplied groups.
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
    group_values: np.ndarray | None = None
    if groups is None:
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
        method = "two-stage stratified random row split"
    else:
        group_series = pd.Series(groups).reset_index(drop=True)
        if len(group_series) != len(target):
            raise DatasetValidationError("Group values must have the same number of rows as the target.")
        if group_series.isna().any():
            raise DatasetValidationError("Group values contain missing values.")
        group_values = group_series.to_numpy()
        group_counts = pd.DataFrame(
            {"group": group_values, "label": target}
        ).groupby("label", observed=True)["group"].nunique()
        if (group_counts < 3).any():
            raise DatasetValidationError(
                "Each class must occur in at least three distinct groups for group-aware splitting."
            )
        try:
            test_splitter = GroupShuffleSplit(
                n_splits=1, test_size=test_fraction, random_state=random_state
            )
            train_validation_indices, test_indices = next(
                test_splitter.split(row_indices, target, group_values)
            )
            relative_validation_fraction = validation_fraction / (
                train_fraction + validation_fraction
            )
            validation_splitter = GroupShuffleSplit(
                n_splits=1,
                test_size=relative_validation_fraction,
                random_state=random_state + 1,
            )
            train_relative, validation_relative = next(
                validation_splitter.split(
                    train_validation_indices,
                    target.iloc[train_validation_indices],
                    group_values[train_validation_indices],
                )
            )
            train_indices = train_validation_indices[train_relative]
            validation_indices = train_validation_indices[validation_relative]
        except ValueError as exc:
            raise DatasetValidationError(
                "The requested group-aware split is not possible. Check group sizes "
                "and ensure every class has enough independent groups."
            ) from exc

        group_sets = [
            set(group_values[indices].tolist())
            for indices in (train_indices, validation_indices, test_indices)
        ]
        if (
            group_sets[0] & group_sets[1]
            or group_sets[0] & group_sets[2]
            or group_sets[1] & group_sets[2]
        ):
            raise RuntimeError("Internal group split validation failed: a group crosses splits.")

        for split_name, indices in (
            ("train", train_indices),
            ("validation", validation_indices),
            ("test", test_indices),
        ):
            present = set(target.iloc[indices].astype(str).unique())
            missing = sorted(set(target.astype(str).unique()) - present)
            if missing:
                raise DatasetValidationError(
                    f"The group-aware {split_name} split is missing target classes: "
                    + ", ".join(missing)
                )
        method = "two-stage group shuffle split; groups are identical model-feature fingerprints"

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
        "method": method,
        "limitations": [
            "Group-aware splitting keeps identical supplied groups in one split.",
            "Feature-fingerprint groups do not establish capture/session independence.",
            "Review temporal and capture-level effects before publishing generalisation claims.",
            "Threshold selection uses validation data; final metrics use the held-out test split.",
        ] if group_values is not None else [
            "This is a row-level split, not a group-aware or time-aware split.",
            "Check duplicate and related network flows across splits before reporting results.",
            "Do not use the test split for model selection or threshold tuning.",
        ],
    }
    if group_values is not None:
        result["group_counts"] = {
            "total": int(pd.Series(group_values).nunique()),
            "train": int(pd.Series(group_values[train_indices]).nunique()),
            "validation": int(pd.Series(group_values[validation_indices]).nunique()),
            "test": int(pd.Series(group_values[test_indices]).nunique()),
        }

    combined = np.concatenate(
        [result["train"], result["validation"], result["test"]]
    )
    if len(np.unique(combined)) != len(target) or not np.array_equal(
        np.sort(combined), row_indices
    ):
        raise RuntimeError("Internal split validation failed: indices are not disjoint and exhaustive.")

    return result
