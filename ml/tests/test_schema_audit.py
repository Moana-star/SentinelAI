import json

from sentinelai_ml.schema_audit import audit_feature_schema


def test_flags_identifiers_timestamps_and_possible_target_proxies():
    report = audit_feature_schema(
        ["Flow ID", "Timestamp", "Source IP", "Destination Port", "Flow Duration", "Label"],
        target_column="Label",
    )

    categories = {item["category"] for item in report["findings"]}
    assert categories == {"identifier", "timestamp", "endpoint_or_capture_context"}
    assert report["review_required"] is True
    assert report["automatic_exclusions"] == []


def test_does_not_flag_target_column_itself():
    report = audit_feature_schema(["duration", "Label"], target_column="Label")

    assert report["findings"] == []
    assert report["review_required"] is False


def test_flags_possible_label_proxy_but_does_not_prove_leakage():
    report = audit_feature_schema(
        ["duration", "Attack Type", "Protocol"], target_column="Label"
    )

    assert report["findings"][0]["category"] == "possible_target_proxy"
    assert "not proof" in report["notes"][0].lower()


def test_schema_audit_is_json_serialisable():
    report = audit_feature_schema(
        ["Flow ID", "duration", "Label"], target_column="Label"
    )

    assert json.loads(json.dumps(report))["flagged_feature_count"] == 1


def test_flags_generic_record_id_and_alternative_attack_label():
    report = audit_feature_schema(
        ["id", "dur", "attack_cat", "label"], target_column="label"
    )
    findings = {item["column"]: item["category"] for item in report["findings"]}
    assert findings == {"id": "identifier", "attack_cat": "possible_target_proxy"}
