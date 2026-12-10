"""Fail-closed malware scanning through a protected HTTPS gateway or private ClamAV socket."""

import json
import socket
import struct
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        return None


def _open_gateway(request, timeout):
    return build_opener(_RejectRedirects()).open(request, timeout=timeout)


def _scan_via_https_gateway(file_obj):
    endpoint = settings.EVIDENCE_SCANNER_URL
    token = settings.EVIDENCE_SCANNER_TOKEN
    if not endpoint or not token:
        return "pending", "", "Authenticated malware-scanning gateway is not configured."
    parsed = urlparse(endpoint)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return "error", "", "The malware-scanning gateway must be a valid HTTPS URL."
    try:
        file_obj.seek(0)
        payload = file_obj.read(settings.MAX_EVIDENCE_ATTACHMENT_BYTES + 1)
        if len(payload) > settings.MAX_EVIDENCE_ATTACHMENT_BYTES:
            return "error", "", "Evidence exceeds the configured malware-scanning size limit."
        request = Request(
            endpoint.rstrip("/") + "/scan",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/octet-stream",
                "Accept": "application/json",
            },
            method="POST",
        )
        with _open_gateway(request, timeout=settings.EVIDENCE_CLAMAV_TIMEOUT_SECONDS) as response:
            result = json.loads(response.read(16_384).decode("utf-8"))
        status = str(result.get("status", "")).lower()
        if status not in {"clean", "infected"}:
            return "error", str(result.get("engine", ""))[:80], "Scanner gateway returned an invalid scan status."
        return status, str(result.get("engine", "ClamAV"))[:80], str(result.get("detail", ""))[:255]
    except HTTPError as exc:
        return "error", "", f"Malware-scanning gateway returned HTTP {exc.code}."
    except (URLError, TimeoutError, OSError, ValueError, UnicodeDecodeError) as exc:
        return "error", "", f"Malware-scanning gateway failed: {type(exc).__name__}"
    finally:
        file_obj.seek(0)


def scan_evidence_file(file_obj):
    """Return a persisted scan result; scanner absence or failure is never clean."""
    if settings.EVIDENCE_SCANNER_URL:
        return _scan_via_https_gateway(file_obj)

    host = settings.EVIDENCE_CLAMAV_HOST
    if not host:
        return "pending", "", "No ClamAV scanner is configured."

    engine = f"ClamAV@{host}:{settings.EVIDENCE_CLAMAV_PORT}"[:80]
    try:
        file_obj.seek(0)
        with socket.create_connection(
            (host, settings.EVIDENCE_CLAMAV_PORT),
            timeout=settings.EVIDENCE_CLAMAV_TIMEOUT_SECONDS,
        ) as connection:
            connection.settimeout(settings.EVIDENCE_CLAMAV_TIMEOUT_SECONDS)
            connection.sendall(b"zINSTREAM\0")
            while True:
                chunk = file_obj.read(64 * 1024)
                if not chunk:
                    break
                connection.sendall(struct.pack("!I", len(chunk)))
                connection.sendall(chunk)
            connection.sendall(struct.pack("!I", 0))
            response = bytearray()
            while b"\0" not in response and len(response) < 1024:
                part = connection.recv(256)
                if not part:
                    break
                response.extend(part)
        message = bytes(response).split(b"\0", 1)[0].decode("utf-8", "replace")
        if message.endswith(" OK"):
            return "clean", engine, "ClamAV scan passed."
        if message.endswith(" FOUND"):
            return "infected", engine, message[:255]
        return "error", engine, (message or "ClamAV returned an unrecognised response.")[:255]
    except (OSError, TimeoutError, ValueError) as exc:
        return "error", engine, f"ClamAV scan failed: {type(exc).__name__}"[:255]
    finally:
        file_obj.seek(0)
