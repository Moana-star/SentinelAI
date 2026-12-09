from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from .dataset_validation import DatasetUploadError, inspect_uploaded_csv


class UploadedCsvInspectionTests(SimpleTestCase):
    def upload(self, name, content):
        return SimpleUploadedFile(name, content.encode("utf-8"), content_type="text/csv")

    def test_valid_csv_is_hashed_and_labelled_without_modifying_content(self):
        source = "Flow Duration,Label\n10,BENIGN\n20,DoS\n"
        uploaded = self.upload("flows.csv", source)
        report = inspect_uploaded_csv(uploaded, target_column="label")

        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["feature_count"], 1)
        self.assertEqual(report["class_distribution"], {"BENIGN": 1, "DoS": 1})
        self.assertTrue(report["basic_checks_passed"])
        self.assertEqual(uploaded.read().decode("utf-8"), source)
        self.assertEqual(len(report["sha256"]), 64)


    def test_storage_file_wrapper_is_inspected(self):
        from django.core.files import File
        from django.core.files.base import ContentFile

        source = "Flow Duration,Label\\n10,BENIGN\\n20,DoS\\n"
        wrapped = File(ContentFile(source.encode("utf-8")), name="flows.csv")
        report = inspect_uploaded_csv(wrapped, target_column="Label")
        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["feature_count"], 1)
        self.assertTrue(report["basic_checks_passed"])

    def test_blank_lines_are_ignored(self):
        uploaded = self.upload("flows.csv", "duration,Label\n\n1,BENIGN\n2,DoS\n")
        report = inspect_uploaded_csv(uploaded, target_column="Label")
        self.assertEqual(report["row_count"], 2)
        self.assertTrue(report["basic_checks_passed"])

    def test_duplicate_columns_after_case_normalisation_are_rejected(self):
        uploaded = self.upload("flows.csv", "Flow ID, flow id ,Label\n1,2,BENIGN\n")
        with self.assertRaises(DatasetUploadError):
            inspect_uploaded_csv(uploaded, target_column="Label")

    def test_duplicate_columns_with_punctuation_variants_are_rejected(self):
        uploaded = self.upload("flows.csv", "Flow-ID,Flow_ID,Label\n1,2,BENIGN\n")
        with self.assertRaises(DatasetUploadError):
            inspect_uploaded_csv(uploaded, target_column="Label")

    def test_exact_repeated_source_headers_are_preserved_with_stable_names(self):
        uploaded = self.upload(
            "flows.csv",
            "Fwd Header Length,Fwd Header Length,Label\n10,10,BENIGN\n20,20,DoS\n",
        )
        report = inspect_uploaded_csv(uploaded, target_column="Label")
        self.assertEqual(
            report["columns"],
            ["Fwd Header Length", "Fwd Header Length.1", "Label"],
        )
        self.assertEqual(report["duplicate_source_headers"], ["Fwd Header Length"])
        self.assertEqual(report["row_count"], 2)

    def test_missing_target_column_is_rejected(self):
        uploaded = self.upload("flows.csv", "duration,protocol\n1,TCP\n")
        with self.assertRaises(DatasetUploadError):
            inspect_uploaded_csv(uploaded, target_column="Label")

    def test_malformed_row_is_rejected(self):
        uploaded = self.upload("flows.csv", "duration,Label\n1,BENIGN\n2\n")
        with self.assertRaises(DatasetUploadError):
            inspect_uploaded_csv(uploaded, target_column="Label")

    def test_one_class_or_missing_target_does_not_pass_basic_checks(self):
        one_class = self.upload("flows.csv", "duration,Label\n1,BENIGN\n2,BENIGN\n")
        self.assertFalse(inspect_uploaded_csv(one_class, target_column="Label")["basic_checks_passed"])
        missing = self.upload("flows.csv", "duration,Label\n1,\n2,DoS\n")
        self.assertFalse(inspect_uploaded_csv(missing, target_column="Label")["basic_checks_passed"])

    def test_non_csv_extension_is_rejected(self):
        uploaded = self.upload("flows.txt", "duration,Label\n1,BENIGN\n")
        with self.assertRaises(DatasetUploadError):
            inspect_uploaded_csv(uploaded, target_column="Label")
