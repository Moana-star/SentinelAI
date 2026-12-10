from io import BytesIO
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from .evidence_scanning import scan_evidence_file


class _ScannerResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.payload


class EvidenceScannerGatewayTests(SimpleTestCase):
    @override_settings(
        EVIDENCE_SCANNER_URL="https://scanner.example.invalid/",
        EVIDENCE_SCANNER_TOKEN="test-only-token",
        EVIDENCE_CLAMAV_TIMEOUT_SECONDS=3,
        MAX_EVIDENCE_ATTACHMENT_BYTES=1024,
    )
    @patch("api.evidence_scanning._open_gateway")
    def test_gateway_receives_bearer_auth_and_returns_clean_result(self, mocked_urlopen):
        mocked_urlopen.return_value = _ScannerResponse(
            b'{"status":"clean","engine":"ClamAV","detail":"ClamAV scan passed."}'
        )
        sample = BytesIO(b"harmless test content")
        status, engine, detail = scan_evidence_file(sample)
        self.assertEqual((status, engine), ("clean", "ClamAV"))
        self.assertIn("passed", detail)
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Bearer test-only-token")
        self.assertEqual(request.full_url, "https://scanner.example.invalid/scan")
        self.assertEqual(request.data, b"harmless test content")
        self.assertEqual(sample.tell(), 0)

    @override_settings(
        EVIDENCE_SCANNER_URL="https://scanner.example.invalid/",
        EVIDENCE_SCANNER_TOKEN="test-only-token",
        EVIDENCE_CLAMAV_TIMEOUT_SECONDS=3,
        MAX_EVIDENCE_ATTACHMENT_BYTES=1024,
    )
    @patch("api.evidence_scanning._open_gateway")
    def test_gateway_infected_result_never_becomes_clean(self, mocked_urlopen):
        mocked_urlopen.return_value = _ScannerResponse(
            b'{"status":"infected","engine":"ClamAV","detail":"Signature detected."}'
        )
        result = scan_evidence_file(BytesIO(b"test signature"))
        self.assertEqual(result[0], "infected")

    @override_settings(
        EVIDENCE_SCANNER_URL="https://scanner.example.invalid/",
        EVIDENCE_SCANNER_TOKEN="",
    )
    def test_missing_gateway_token_fails_closed(self):
        result = scan_evidence_file(BytesIO(b"sample"))
        self.assertEqual(result[0], "pending")
        self.assertIn("not configured", result[2])

    @override_settings(
        EVIDENCE_SCANNER_URL="http://scanner.example.invalid/",
        EVIDENCE_SCANNER_TOKEN="test-only-token",
    )
    def test_non_https_gateway_is_rejected(self):
        result = scan_evidence_file(BytesIO(b"sample"))
        self.assertEqual(result[0], "error")
        self.assertIn("HTTPS", result[2])
