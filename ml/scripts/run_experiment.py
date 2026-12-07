"""Run and persist a reproducible SentinelAI baseline experiment.

Example (run from the repository root):
    python ml/scripts/run_experiment.py path/to/labelled.csv --target Label \
        --benign-label BENIGN --decisions path/to/feature-decisions.json \
        --dataset-name CICIDS2017 --dataset-version "MachineLearningCSV" \
        --source-url https://www.unb.ca/cic/datasets/ids-2017.html \
        --licence "Record the applicable dataset terms" --download-date 2026-12-02
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.runner import run_recorded_experiment


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a reviewed, provenance-recorded SentinelAI ML experiment."
    )
    parser.add_argument("csv_file", type=Path, help="Path to the labelled source CSV.")
    parser.add_argument("--target", required=True, help="Exact target/label column name.")
    parser.add_argument("--benign-label", required=True, help="Exact benign class label.")
    parser.add_argument(
        "--decisions", required=True, type=Path,
        help="JSON file with an explicit keep/exclude decision and rationale for every schema flag.",
    )
    parser.add_argument("--dataset-name", required=True)
    parser.add_argument("--dataset-version", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--licence", required=True, help="Record the dataset licence/terms.")
    parser.add_argument("--download-date", required=True, help="Download date in YYYY-MM-DD format.")
    parser.add_argument("--output-dir", type=Path, default=Path("research/artifacts"))
    parser.add_argument(
        "--external-test-file",
        type=Path,
        default=None,
        help="Optional untouched official test CSV; training and validation are split only within csv_file.",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--n-estimators", type=int, default=150)
    parser.add_argument("--max-benign-fpr", type=float, default=0.01)
    parser.add_argument("--chunk-size", type=int, default=50_000)
    parser.add_argument("--group-columns", default="", help="Optional comma-separated exact capture/session group columns.")
    parser.add_argument("--timestamp-column", default=None, help="Optional exact timestamp column for temporal diagnostics.")
    parser.add_argument("--explain", action="store_true", help="Generate bounded SHAP explanations for highest-scoring held-out test rows.")
    parser.add_argument("--max-explanation-rows", type=int, default=100, help="Maximum held-out rows explained by SHAP (1-500).")
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()
    provenance = {
        "dataset_name": args.dataset_name,
        "dataset_version": args.dataset_version,
        "source_url": args.source_url,
        "licence": args.licence,
        "download_date": args.download_date,
    }
    try:
        result = run_recorded_experiment(
            args.csv_file,
            target_column=args.target,
            benign_label=args.benign_label,
            decisions_path=args.decisions,
            provenance=provenance,
            output_dir=args.output_dir,
            random_state=args.seed,
            n_estimators=args.n_estimators,
            max_benign_fpr=args.max_benign_fpr,
            chunk_size=args.chunk_size,
            group_columns=tuple(item.strip() for item in args.group_columns.split(",") if item.strip()),
            timestamp_column=args.timestamp_column,
            explain=args.explain,
            max_explanation_rows=args.max_explanation_rows,
            external_test_path=args.external_test_file,
        )
    except DatasetValidationError as error:
        print(f"Experiment stopped safely: {error}", file=sys.stderr)
        return 1

    summary = result["summary"]
    print(json.dumps({
        "run_id": result["run_id"],
        "selected_model": summary["experiment"]["selected_model"],
        "final_test_results": summary["experiment"]["final_test_results"],
        "model_path": result["model_path"],
        "summary_path": result["summary_path"],
    }, indent=2, ensure_ascii=False))
    print(
        "\nReminder: review dataset-specific duplicate, capture and temporal leakage "
        "before treating these results as research findings."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
