import unittest
from unittest.mock import patch

from fastapi import HTTPException

import app as scanner_app


class FakeRequest:
    def __init__(self, chunks=(), content_length=None):
        self.headers = {}
        if content_length is not None:
            self.headers["content-length"] = str(content_length)
        self._chunks = list(chunks)

    async def stream(self):
        for chunk in self._chunks:
            yield chunk


class ScannerGatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_health_requires_configured_token_and_live_clamav(self):
        with patch.object(scanner_app, "SCANNER_API_TOKEN", ""):
            with self.assertRaises(HTTPException) as raised:
                await scanner_app.healthz()
            self.assertEqual(raised.exception.status_code, 503)

        with patch.object(scanner_app, "SCANNER_API_TOKEN", "test-token"), patch.object(
            scanner_app, "clamav_ready", return_value=False
        ):
            with self.assertRaises(HTTPException) as raised:
                await scanner_app.healthz()
            self.assertEqual(raised.exception.status_code, 503)

        with patch.object(scanner_app, "SCANNER_API_TOKEN", "test-token"), patch.object(
            scanner_app, "clamav_ready", return_value=True
        ):
            result = await scanner_app.healthz()
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["engine"], "ClamAV")

    async def test_scan_rejects_missing_gateway_token(self):
        with patch.object(scanner_app, "SCANNER_API_TOKEN", ""):
            with self.assertRaises(HTTPException) as raised:
                await scanner_app.scan(FakeRequest([b"sample"]), "Bearer test-token")
        self.assertEqual(raised.exception.status_code, 503)

    async def test_scan_rejects_invalid_bearer_token(self):
        with patch.object(scanner_app, "SCANNER_API_TOKEN", "expected-token"):
            with self.assertRaises(HTTPException) as raised:
                await scanner_app.scan(FakeRequest([b"sample"]), "Bearer wrong-token")
        self.assertEqual(raised.exception.status_code, 401)

    async def test_scan_enforces_streamed_size_limit(self):
        with patch.object(scanner_app, "SCANNER_API_TOKEN", "test-token"), patch.object(
            scanner_app, "MAX_SCAN_BYTES", 4
        ):
            with self.assertRaises(HTTPException) as raised:
                await scanner_app.scan(FakeRequest([b"123", b"456"]), "Bearer test-token")
        self.assertEqual(raised.exception.status_code, 413)

    async def test_scan_rejects_empty_payload(self):
        with patch.object(scanner_app, "SCANNER_API_TOKEN", "test-token"):
            with self.assertRaises(HTTPException) as raised:
                await scanner_app.scan(FakeRequest([]), "Bearer test-token")
        self.assertEqual(raised.exception.status_code, 400)

    async def test_scan_returns_only_scanner_verdict(self):
        with patch.object(scanner_app, "SCANNER_API_TOKEN", "test-token"), patch.object(
            scanner_app, "scan_bytes", return_value={
                "status": "clean", "engine": "ClamAV", "detail": "ClamAV scan passed."
            }
        ) as scan_bytes:
            result = await scanner_app.scan(FakeRequest([b"benign"]), "Bearer test-token")
        self.assertEqual(result["status"], "clean")
        scan_bytes.assert_called_once_with(b"benign")

    async def test_scan_fails_closed_when_clamav_is_unavailable(self):
        with patch.object(scanner_app, "SCANNER_API_TOKEN", "test-token"), patch.object(
            scanner_app, "scan_bytes", side_effect=OSError("offline")
        ):
            with self.assertRaises(HTTPException) as raised:
                await scanner_app.scan(FakeRequest([b"sample"]), "Bearer test-token")
        self.assertEqual(raised.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
