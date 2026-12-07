import json

import pandas as pd
import pytest

from sentinelai_ml.dataset import (
    DatasetValidationError,
    calculate_sha256,
    inspect_csv,
    read_column_names,
)


def test_inspection_counts_rows_labels_and_missing_values(tmp_path):
    dataset = tmp_path / "flows.csv"
    pd.DataFrame(
        {
            " Flow Duration ": [12, 18, None, 27],
            "Protocol": ["TCP", "UDP", "TCP", "TCP"],
            "Label": ["BENIGN", "DoS", "BENIGN", "DoS"],
        }
    ).to_csv(dataset, index=False)

    report = inspect_csv(dataset, "Label", chunk_size=2)

    assert report["row_count"] == 4
    assert report["column_count"] == 3
    assert report["target_column"] == "Label"
    assert report["class_distribution"] == {"BENIGN": 2, "DoS": 2}
    assert report["missing_values"]["Flow Duration"] == 1
    assert report["ready_for_training"] is True
    assert report["feature_schema_audit"]["review_required"] is False


def test_missing_target_column_is_rejected(tmp_path):
    dataset = tmp_path / "flows.csv"
    pd.DataFrame({"duration": [1, 2], "class": ["normal", "attack"]}).to_csv(
        dataset, index=False
    )

    with pytest.raises(DatasetValidationError, match="Target column"):
        inspect_csv(dataset, "Label")


def test_duplicate_source_headers_are_preserved_and_flagged_for_review(tmp_path):
    dataset = tmp_path / "duplicate.csv"
    dataset.write_text(
        "duration,duration,Label\n1,10,BENIGN\n2,20,DDoS\n",
        encoding="utf-8",
    )

    columns = read_column_names(dataset)
    report = inspect_csv(dataset, "Label")

    assert columns == ["duration", "duration.1", "Label"]
    assert report["columns"] == columns
    assert report["duplicate_source_headers"] == ["duration"]
    assert report["ready_for_training"] is True
    assert any(
        finding["column"] == "duration.1"
        and finding["category"] == "duplicate_source_column"
        for finding in report["feature_schema_audit"]["findings"]
    )


def test_header_only_file_is_rejected(tmp_path):
    dataset = tmp_path / "empty.csv"
    dataset.write_text("duration,Label\n", encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="no data rows"):
        inspect_csv(dataset, "Label")


def test_single_class_dataset_is_not_marked_ready(tmp_path):
    dataset = tmp_path / "one-class.csv"
    pd.DataFrame({"duration": [1, 2, 3], "Label": ["BENIGN"] * 3}).to_csv(
        dataset, index=False
    )

    report = inspect_csv(dataset, "Label")

    assert report["ready_for_training"] is False


def test_inspection_report_is_json_serialisable(tmp_path):
    dataset = tmp_path / "flows.csv"
    pd.DataFrame({"duration": [1, 2], "Label": ["normal", "attack"]}).to_csv(
        dataset, index=False
    )

    report = inspect_csv(dataset, "Label")

    assert json.loads(json.dumps(report))["row_count"] == 2



def test_blank_target_labels_are_counted_as_missing(tmp_path):
    dataset = tmp_path / "blank-labels.csv"
    pd.DataFrame(
        {"duration": [1, 2, 3], "Label": ["BENIGN", "   ", "DoS"]}
    ).to_csv(dataset, index=False)

    report = inspect_csv(dataset, "Label")

    assert report["missing_target_rows"] == 1
    assert report["rows_with_usable_labels"] == 2
    assert report["ready_for_training"] is False


def test_infinite_numeric_values_are_counted_separately(tmp_path):
    dataset = tmp_path / "infinite.csv"
    pd.DataFrame(
        {"duration": [1.0, float("inf"), None], "Label": ["normal", "attack", "normal"]}
    ).to_csv(dataset, index=False)

    report = inspect_csv(dataset, "Label")

    assert report["numeric_infinite_values"] == 1
    assert report["missing_values"]["duration"] == 1



def test_sha256_checksum_is_stable(tmp_path):
    dataset = tmp_path / "sample.csv"
    dataset.write_bytes(b"duration,Label\n10,normal\n20,attack\n")

    assert calculate_sha256(dataset) == (
        "cb5d38db3656d84711022afc31e067aa0b01046127efb71ab7febb8d9d8ef125"
    )


def test_feature_cleaning_requirement_is_reported(tmp_path):
    dataset = tmp_path / "feature-cleaning.csv"
    pd.DataFrame(
        {
            "duration": [1.0, float("inf"), None, 4.0],
            "Label": ["normal", "attack", "normal", "attack"],
        }
    ).to_csv(dataset, index=False)

    report = inspect_csv(dataset, "Label")

    assert report["ready_for_training"] is True
    assert report["requires_feature_cleaning"] is True
