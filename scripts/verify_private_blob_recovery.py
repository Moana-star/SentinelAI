"""Verify private Vercel Blob backup and restore with a synthetic canary object.

This deliberately does not read production dataset records or export user data.
It proves authenticated private-object write, read, encrypted backup, restore,
checksum verification, and cleanup using a disposable synthetic CSV.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from io import BytesIO

from vercel.blob import sync as blob


def require_env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Required environment variable {name} is not configured.")
    return value


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def gpg_encrypt(source: Path, destination: Path, passphrase: str) -> None:
    subprocess.run(
        [
            "gpg", "--batch", "--yes", "--pinentry-mode", "loopback",
            "--passphrase-fd", "0", "--symmetric", "--cipher-algo", "AES256",
            "--output", str(destination), str(source),
        ],
        input=passphrase.encode("utf-8"),
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )


def gpg_decrypt(source: Path, destination: Path, passphrase: str) -> None:
    subprocess.run(
        [
            "gpg", "--batch", "--yes", "--pinentry-mode", "loopback",
            "--passphrase-fd", "0", "--decrypt", "--output", str(destination),
            str(source),
        ],
        input=passphrase.encode("utf-8"),
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )


def upload_private(path: str, payload: bytes) -> str:
    result = blob.put_blob(
        path,
        BytesIO(payload),
        access="private",
        content_length=len(payload),
        add_random_suffix=True,
    )
    return result.pathname


def read_private(path: str) -> bytes:
    result = blob.get_blob(path, access="private")
    body = result.body
    return body if isinstance(body, bytes) else bytes(body)


def backup() -> None:
    passphrase = require_env("BACKUP_ENCRYPTION_PASSPHRASE")
    run_id = require_env("GITHUB_RUN_ID")
    payload = (
        "Flow Duration,Total Fwd Packets,Total Backward Packets,Label\n"
        "100,4,2,BENIGN\n"
        "250,30,1,DoS\n"
        "400,50,0,DDoS\n"
    ).encode("utf-8")
    source_path = ""
    source_path_base = f"sentinelai/recovery-verification/{run_id}/source.csv"

    local_source = Path("sentinelai-blob-canary.csv")
    encrypted = Path("sentinelai-blob-canary.csv.gpg")
    local_source.write_bytes(payload)
    try:
        source_path = upload_private(source_path_base, payload)
        head = blob.head_blob(source_path)
        if head.size != len(payload):
            raise RuntimeError("Private Blob metadata size did not match the uploaded canary.")
        downloaded = read_private(source_path)
        if sha256(downloaded) != sha256(payload):
            raise RuntimeError("Private Blob read-back checksum did not match the source.")
        gpg_encrypt(local_source, encrypted, passphrase)
        manifest = {
            "format": "synthetic private Blob recovery canary",
            "source_path": source_path,
            "sha256": sha256(payload),
            "size_bytes": len(payload),
            "github_run_id": run_id,
        }
        Path("sentinelai-blob-canary-manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        print("Private Blob upload and authenticated read-back passed.")
        print("AES-256 encrypted canary backup and checksum manifest created.")
    except Exception:
        if source_path:
            try:
                blob.delete_blob(source_path)
            except Exception:
                pass
        raise
    finally:
        local_source.unlink(missing_ok=True)


def restore() -> None:
    passphrase = require_env("BACKUP_ENCRYPTION_PASSPHRASE")
    run_id = require_env("GITHUB_RUN_ID")
    manifest = json.loads(
        Path("sentinelai-blob-canary-manifest.json").read_text(encoding="utf-8")
    )
    source_path = manifest["source_path"]
    encrypted = Path("sentinelai-blob-canary.csv.gpg")
    restored_file = Path("sentinelai-blob-canary-restored.csv")
    restored_path = ""
    try:
        gpg_decrypt(encrypted, restored_file, passphrase)
        restored_bytes = restored_file.read_bytes()
        if len(restored_bytes) != manifest["size_bytes"]:
            raise RuntimeError("Decrypted backup size did not match the manifest.")
        if sha256(restored_bytes) != manifest["sha256"]:
            raise RuntimeError("Decrypted backup checksum did not match the manifest.")

        restored_path = upload_private(
            f"sentinelai/recovery-verification/{run_id}/restored.csv",
            restored_bytes,
        )
        restored_head = blob.head_blob(restored_path)
        restored_readback = read_private(restored_path)
        if restored_head.size != manifest["size_bytes"]:
            raise RuntimeError("Restored private Blob size did not match the manifest.")
        if sha256(restored_readback) != manifest["sha256"]:
            raise RuntimeError("Restored private Blob checksum did not match the manifest.")

        blob.delete_blob(source_path)
        blob.delete_blob(restored_path)
        print("Encrypted backup decrypted successfully.")
        print("Restored private Blob object passed size and SHA-256 verification.")
        print("Both disposable canary objects were deleted after verification.")
    finally:
        restored_file.unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"backup", "restore"}:
        raise SystemExit("Usage: verify_private_blob_recovery.py backup|restore")
    require_env("BLOB_READ_WRITE_TOKEN")
    if sys.argv[1] == "backup":
        backup()
    else:
        restore()
