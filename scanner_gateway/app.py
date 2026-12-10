"""Authenticated, stateless HTTPS adapter for a private ClamAV daemon."""

import hmac
import os
import socket
import struct

from fastapi import FastAPI, Header, HTTPException, Request

app = FastAPI(title="SentinelAI Malware Scanner", docs_url=None, redoc_url=None)
MAX_SCAN_BYTES = int(os.getenv("MAX_SCAN_BYTES", str(10 * 1024 * 1024)))
CLAMAV_HOST = os.getenv("CLAMAV_HOST", "clamav")
CLAMAV_PORT = int(os.getenv("CLAMAV_PORT", "3310"))
CLAMAV_TIMEOUT_SECONDS = float(os.getenv("CLAMAV_TIMEOUT_SECONDS", "3"))
SCANNER_API_TOKEN = os.getenv("SCANNER_API_TOKEN", "")


def clamav_ready() -> bool:
    """Check that the private ClamAV daemon responds to its protocol ping."""
    try:
        with socket.create_connection(
            (CLAMAV_HOST, CLAMAV_PORT), timeout=CLAMAV_TIMEOUT_SECONDS
        ) as connection:
            connection.settimeout(CLAMAV_TIMEOUT_SECONDS)
            connection.sendall(b"zPING\0")
            response = connection.recv(64)
        return response.strip(b"\0") == b"PONG"
    except (OSError, TimeoutError):
        return False


@app.get("/healthz")
async def healthz():
    if not SCANNER_API_TOKEN:
        raise HTTPException(status_code=503, detail="Scanner gateway is not configured.")
    if not clamav_ready():
        raise HTTPException(status_code=503, detail="ClamAV is not ready.")
    return {"status": "ok", "service": "SentinelAI scanner gateway", "engine": "ClamAV"}


def scan_bytes(payload: bytes):
    with socket.create_connection((CLAMAV_HOST, CLAMAV_PORT), timeout=8) as connection:
        connection.settimeout(8)
        connection.sendall(b"zINSTREAM\0")
        for offset in range(0, len(payload), 64 * 1024):
            chunk = payload[offset:offset + 64 * 1024]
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
        return {"status": "clean", "engine": "ClamAV", "detail": "ClamAV scan passed."}
    if message.endswith(" FOUND"):
        return {"status": "infected", "engine": "ClamAV", "detail": "ClamAV detected a malware test signature."}
    raise RuntimeError("ClamAV returned an unrecognised scan response.")


@app.post("/scan")
async def scan(request: Request, authorization: str = Header(default="")):
    if not SCANNER_API_TOKEN:
        raise HTTPException(status_code=503, detail="Scanner gateway is not configured.")
    supplied = authorization.removeprefix("Bearer ").strip()
    if not hmac.compare_digest(supplied, SCANNER_API_TOKEN):
        raise HTTPException(status_code=401, detail="Unauthorised.")
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_SCAN_BYTES:
                raise HTTPException(status_code=413, detail="File exceeds scan size limit.")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid content length.")
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > MAX_SCAN_BYTES:
            raise HTTPException(status_code=413, detail="File exceeds scan size limit.")
        payload.extend(chunk)
    if not payload:
        raise HTTPException(status_code=400, detail="File is empty.")
    try:
        return scan_bytes(bytes(payload))
    except (OSError, TimeoutError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail="ClamAV is unavailable or returned an invalid response.") from exc
