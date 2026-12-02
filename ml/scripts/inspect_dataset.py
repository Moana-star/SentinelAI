"""Inspect a labelled CSV dataset without changing the original file.

Example:
    python scripts/inspect_dataset.py ../research/datasets/sample.csv --target Label
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from sentinelai_ml.dataset import DatasetValidationError, inspect_csv


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inspect a labelled network-flow CSV before model training."
    )
    parser.add_argument("csv_file", type=Path, help="Path to the source CSV file.")
    parser.add_argument(
        "--target",
        required=True,
        help="Name of the label column, for example: Label.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=50_000,
        help="Rows read at a time (default: 50000).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path for saving the JSON inspection report.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()

    try:
        report = inspect_csv(args.csv_file, args.target, args.chunk_size)
    except DatasetValidationError as error:
        print(f"Dataset inspection failed: {error}", file=sys.stderr)
        return 1

    report_text = json.dumps(report, indent=2, ensure_ascii=False)
    print(report_text)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report_text + "\n", encoding="utf-8")
        print(f"\nReport saved to: {args.output}")

    if not report["ready_for_training"]:
        print(
            "\nReview required: the file does not yet meet the basic "
            "label checks for model training.",
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
