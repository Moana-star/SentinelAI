#!/usr/bin/env python3
"""Acquire pinned UNSW-NB15 train/test CSV mirrors and verify SHA-256."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OFFICIAL_DATASET_URL = "https://research.unsw.edu.au/projects/unsw-nb15-dataset"
MIRROR_REPOSITORY = "Mouwiya/UNSW-NB15-small"
MIRROR_REVISION = "6f5f54594dfc80c84264aec4c7cc3d9b162f1e2f"
FILES = {
    "UNSW_NB15_training-set.csv": {
        "sha256": "bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa",
        "size_bytes": 32293018,
        "expected_rows": 175341,
    },
    "UNSW_NB15_testing-set.csv": {
        "sha256": "734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559",
        "size_bytes": 15380800,
        "expected_rows": 82332,
    },
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(filename: str, metadata: dict, destination: Path) -> dict:
    url = (
        f"https://huggingface.co/datasets/{MIRROR_REPOSITORY}/resolve/"
        f"{MIRROR_REVISION}/{filename}"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SentinelAI-research-dataset-acquisition/1.0"},
    )
    temporary_path: Path | None = None
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            with tempfile.NamedTemporaryFile(
                dir=destination.parent,
                prefix=".sentinelai-unsw-download-",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    temporary.write(chunk)

        actual_size = temporary_path.stat().st_size
        actual_hash = sha256_file(temporary_path)
        if actual_size != metadata["size_bytes"]:
            raise RuntimeError(
                f"{filename}: size mismatch; expected {metadata['size_bytes']}, received {actual_size}."
            )
        if actual_hash != metadata["sha256"]:
            raise RuntimeError(
                f"{filename}: SHA-256 mismatch; expected {metadata['sha256']}, received {actual_hash}."
            )
        os.replace(temporary_path, destination)
        temporary_path = None
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()

    return {
        "filename": filename,
        "official_expected_rows": metadata["expected_rows"],
        "file_size_bytes": destination.stat().st_size,
        "sha256": sha256_file(destination),
        "official_dataset_url": OFFICIAL_DATASET_URL,
        "download_mirror_url": url,
        "mirror_repository": MIRROR_REPOSITORY,
        "mirror_revision": MIRROR_REVISION,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("research/datasets/unsw_nb15"),
    )
    args = parser.parse_args()

    manifests = []
    try:
        for filename, metadata in FILES.items():
            manifest = download_file(
                filename, metadata, args.output_dir / filename
            )
            manifests.append(manifest)
        summary = {
            "dataset": "UNSW-NB15",
            "target_column": "label",
            "benign_label": "0",
            "attack_label": "1",
            "official_training_rows": 175341,
            "official_testing_rows": 82332,
            "terms": (
                "UNSW grants free use in perpetuity for academic research; "
                "commercial use must be agreed by the authors. Cite the "
                "provider-designated UNSW-NB15 papers. Raw benchmark files "
                "are not committed or uploaded as workflow artifacts."
            ),
            "citation": (
                "N. Moustafa and J. Slay, UNSW-NB15: a comprehensive data set "
                "for network intrusion detection systems, MilCIS, 2015; "
                "and The evaluation of Network Anomaly Detection Systems, "
                "Information Security Journal, 2016."
            ),
            "files": manifests,
            "limitations": [
                "The download mirror is a third-party transport copy pinned to a fixed revision.",
                "Published mirror SHA-256 values verify byte identity with that mirror revision, not an independently signed checksum from UNSW.",
                "The original official train/test partition is preserved by the experiment runner.",
                "The dataset represents a laboratory collection and does not prove current live-network effectiveness.",
            ],
        }
        args.output_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = args.output_dir / "unsw-nb15-provenance.json"
        manifest_path.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except Exception as error:
        print(
            f"UNSW-NB15 acquisition failed: {type(error).__name__}: {error}",
            file=sys.stderr,
        )
        return 1

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
