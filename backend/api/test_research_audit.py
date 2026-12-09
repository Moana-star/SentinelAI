from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

from .research_audit import audit_research_csv


class ResearchAuditTests(SimpleTestCase):
    def audit(self, source):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "flows.csv"
            path.write_text(source, encoding="utf-8")
            return audit_research_csv(path, target_column="Label")

    def test_detects_duplicate_rows_and_compares_duplicate_features(self):
        report = self.audit(
            "Fwd Header Length,Fwd Header Length.1,Destination Port,Label\n"
            "10,10,80,BENIGN\n"
            "10,10,80,BENIGN\n"
            "20,20,443,DoS\n"
        )
        self.assertEqual(report["rows_examined"], 3)
        self.assertEqual(report["exact_duplicate_rows_after_first_occurrence"], 1)
        self.assertTrue(report["duplicate_feature_comparison"]["exact_match"])
        self.assertEqual(report["duplicate_feature_comparison"]["equal_rows"], 3)
        self.assertEqual(report["destination_port_analysis"]["distinct_nonempty_ports"], 2)
        self.assertTrue(report["human_review_required"])

    def test_duplicate_hash_preserves_field_boundaries_and_whitespace(self):
        report = self.audit(
            "Feature,Label\n"
            '"left\x1fmiddle",right\n'
            'left,"middle\x1fright"\n'
            '" value ",BENIGN\n'
            "value,BENIGN\n"
        )
        self.assertEqual(report["exact_duplicate_rows_after_first_occurrence"], 0)

    def test_detects_feature_duplicates_with_conflicting_labels(self):
        report = self.audit(
            "Feature,Other,Label\n"
            "1,alpha,BENIGN\n"
            "1,alpha,DoS\n"
            "2,beta,BENIGN\n"
            "1,alpha,BENIGN\n"
        )
        self.assertEqual(report["duplicate_feature_rows_after_first_occurrence"], 2)
        self.assertEqual(report["conflicting_label_duplicate_rows"], 1)
        self.assertEqual(report["conflicting_label_duplicate_groups"], 1)
        finding = next(item for item in report["findings"] if item["column"] == "__feature_rows__")
        self.assertEqual(finding["conflicting_label_duplicate_groups"], 1)

    def test_reports_missing_and_infinite_numeric_values(self):
        report = self.audit(
            "Duration,Destination Port,Label\n"
            "1,80,BENIGN\n"
            ",443,DoS\n"
            "inf,53,DoS\n"
        )
        duration = next(item for item in report["numeric_missing_and_infinite"] if item["column"] == "Duration")
        self.assertEqual(duration["missing_values"], 1)
        self.assertEqual(duration["infinite_values"], 1)

    def test_never_auto_approves_or_claims_no_leakage(self):
        report = self.audit("Duration,Label\n1,BENIGN\n2,DoS\n")
        self.assertTrue(report["human_review_required"])
        self.assertTrue(any("does not prove absence" in item for item in report["limitations"]))

    def test_matches_literal_duplicate_source_headers(self):
        report = self.audit(
            "Fwd Header Length,Fwd Header Length,Label\n"
            "10,10,BENIGN\n"
            "20,20,DoS\n"
        )
        self.assertTrue(report["duplicate_feature_comparison"]["exact_match"])
        self.assertEqual(report["duplicate_feature_comparison"]["compared_rows"], 2)
