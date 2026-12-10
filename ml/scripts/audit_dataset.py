"""CLI for descriptive duplicate, group and timestamp diagnostics."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
import pandas as pd
from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.leakage_audit import audit_dataset_leakage
from sentinelai_ml.feature_relationships import audit_feature_relationships


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit duplicate, group and timestamp risks in a labelled CSV.")
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--target", required=True, help="Exact target column.")
    parser.add_argument("--group-columns", default="", help="Comma-separated exact group columns.")
    parser.add_argument("--timestamp-column", default=None, help="Exact timestamp column.")
    parser.add_argument("--output", type=Path, help="Optional JSON report path.")
    parser.add_argument("--max-features", type=int, default=40, help="Maximum non-target features for pairwise relationship analysis.")
    args = parser.parse_args()
    if not args.csv_file.is_file() or args.csv_file.suffix.lower() != ".csv":
        print("Audit failed: provide an existing CSV file.", file=sys.stderr)
        return 1
    try:
        frame = pd.read_csv(args.csv_file, low_memory=False)
        groups = [item.strip() for item in args.group_columns.split(",") if item.strip()]
        report = audit_dataset_leakage(frame, target_column=args.target, group_columns=groups, timestamp_column=args.timestamp_column)
    except (OSError, UnicodeError, pd.errors.ParserError, DatasetValidationError) as error:
        print(f"Audit failed: {error}", file=sys.stderr)
        return 1
    report["feature_relationships"] = audit_feature_relationships(
        frame, target_column=args.target, max_features=args.max_features
    )
    report["file_name"] = args.csv_file.name
    report["note"] = "No split was supplied; cross-split duplicate and group checks require a proposed split."
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"\nReport saved to: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
