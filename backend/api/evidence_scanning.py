"""Fail-closed ClamAV scanning for private case evidence."""

import socket
import struct

from django.conf import settings
from django.utils import timezone


def scan_evidence_file(file_obj):
    """Return a persisted scan result; never treats scanner failure as clean."""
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
            connection.sendall(b"zINSTREAM\\0")
            while True:
                chunk = file_obj.read(64 * 1024)
                if not chunk:
                    break
                connection.sendall(struct.pack("!I", len(chunk)))
                connection.sendall(chunk)
            connection.sendall(struct.pack("!I", 0))
            response = bytearray()
            while b"\\0" not in response and len(response) < 1024:
                part = connection.recv(256)
                if not part:
                    break
                response.extend(part)
        message = bytes(response).split(b"\\0", 1)[0].decode("utf-8", "replace")
        if message.endswith(" OK"):
            return "clean", engine, "ClamAV scan passed."
        if message.endswith(" FOUND"):
            return "infected", engine, message[:255]
        return "error", engine, (message or "ClamAV returned an unrecognised response.")[:255]
    except (OSError, TimeoutError, ValueError) as exc:
        return "error", engine, f"ClamAV scan failed: {type(exc).__name__}"[:255]
    finally:
        file_obj.seek(0)
