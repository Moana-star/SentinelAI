#!/usr/bin/env python3
"""Acquire a pinned CICIDS2017 DDoS CSV mirror and verify its SHA-256."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, tempfile, urllib.request
from datetime import datetime, timezone
from pathlib import Path

SOURCE_URL = "https://huggingface.co/datasets/c01dsnap/CIC-IDS2017/resolve/main/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"
OFFICIAL_DATASET_URL = "https://www.unb.ca/cic/datasets/ids-2017.html"
EXPECTED_SHA256 = "6ff1580f5f81c0ae28a26f7631721018577f5f7c5e0feac28b795fcfe7b411ee"
FILENAME = "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def download(destination: Path) -> dict:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "SentinelAI-research-dataset-acquisition/1.0"})
    temporary_path = None
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".sentinelai-download-", delete=False) as temporary:
                temporary_path = Path(temporary.name)
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    temporary.write(chunk)
        actual_hash = sha256_file(temporary_path)
        if actual_hash != EXPECTED_SHA256:
            raise RuntimeError(f"Checksum mismatch: expected {EXPECTED_SHA256}; received {actual_hash}.")
        if temporary_path.stat().st_size < 1_000_000:
            raise RuntimeError("Downloaded file is unexpectedly small.")
        os.replace(temporary_path, destination)
        temporary_path = None
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()
    manifest = {
        "dataset": "CICIDS2017",
        "selected_file": FILENAME,
        "scope": "Friday afternoon DDoS labelled flow CSV; not the complete CICIDS2017 collection",
        "target_column": "Label",
        "expected_benign_label": "BENIGN",
        "official_dataset_url": OFFICIAL_DATASET_URL,
        "download_mirror_url": SOURCE_URL,
        "mirror_revision": "c01dsnap/CIC-IDS2017 file commit ab9327e",
        "sha256": sha256_file(destination),
        "file_size_bytes": destination.stat().st_size,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "licence_status": "Mirror metadata reports 'other'; verify current official dataset terms before redistribution or publication.",
        "research_citation": "Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani, Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization, ICISSP, 2018.",
        "limitations": [
            "One labelled day/attack-scenario CSV, not the full benchmark.",
            "Third-party mirror; checksum verification pins downloaded bytes.",
            "Dataset-specific duplicate, capture and temporal leakage review remains necessary.",
            "No model performance is implied by acquisition or inspection."
        ]
    }
    manifest_path = destination.with_suffix(destination.suffix + ".provenance.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("research/datasets/acquired"))
    args = parser.parse_args()
    destination = args.output_dir / FILENAME
    try:
        manifest = download(destination)
    except Exception as error:
        print(f"Dataset acquisition failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(manifest, indent=2))
    print(f"CSV saved to: {destination}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
