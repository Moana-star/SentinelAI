"""Run repeated random-split experiments and summarise median/IQR variability.

This is a sensitivity analysis across independent seeded row-stratified splits.
It is not a substitute for capture-aware or time-aware external validation.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from sentinelai_ml.dataset import DatasetValidationError
from sentinelai_ml.runner import run_recorded_experiment


METRIC_PATHS = {
    "test_macro_f1": ("experiment", "final_test_results", "f1_macro"),
    "test_attack_f1": ("experiment", "final_test_results", "binary_alert_metrics", "attack_f1"),
    "test_benign_false_positive_rate": ("experiment", "final_test_results", "binary_alert_metrics", "benign_false_positive_rate"),
    "test_false_alerts_per_10000_benign": ("experiment", "final_test_results", "binary_alert_metrics", "false_alerts_per_10000_benign"),
    "test_inference_seconds_per_row": ("experiment", "final_test_results", "prediction_seconds_per_row"),
    "test_inference_rows_per_second": ("experiment", "final_test_results", "prediction_rows_per_second"),
    "test_inference_rss_delta_bytes": ("experiment", "final_test_results", "inference_rss_delta_bytes"),
}


def nested_value(record: dict[str, Any], path: tuple[str, ...]) -> Any:
    value: Any = record
    for key in path:
        value = value[key]
    return value


def describe(values: list[float]) -> dict[str, float]:
    if not values:
        raise ValueError("Cannot summarise an empty metric.")
    if len(values) == 1:
        q1 = q3 = values[0]
    else:
        q1, q3 = statistics.quantiles(values, n=4, method="inclusive")[0], statistics.quantiles(values, n=4, method="inclusive")[2]
    return {
        "median": float(statistics.median(values)),
        "q1": float(q1),
        "q3": float(q3),
        "iqr": float(q3 - q1),
        "replicates": len(values),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Repeat SentinelAI experiments across multiple random seeds."
    )
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--target", required=True)
    parser.add_argument("--benign-label", required=True)
    parser.add_argument("--decisions", required=True, type=Path)
    parser.add_argument("--dataset-name", required=True)
    parser.add_argument("--dataset-version", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--licence", required=True)
    parser.add_argument("--download-date", required=True)
    parser.add_argument("--seeds", default="42,43,44,45,46")
    parser.add_argument("--output-dir", type=Path, default=Path("research/seed_sweeps"))
    parser.add_argument("--n-estimators", type=int, default=150)
    parser.add_argument("--max-benign-fpr", type=float, default=0.01)
    parser.add_argument("--group-columns", default="")
    parser.add_argument("--timestamp-column", default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        seeds = [int(item.strip()) for item in args.seeds.split(",") if item.strip()]
        if len(seeds) < 5 or len(set(seeds)) != len(seeds):
            raise DatasetValidationError("Provide at least five distinct random seeds.")
        if any(seed < 0 or seed > 2**32 - 1 for seed in seeds):
            raise DatasetValidationError("Seeds must be between 0 and 4294967295.")

        provenance = {
            "dataset_name": args.dataset_name,
            "dataset_version": args.dataset_version,
            "source_url": args.source_url,
            "licence": args.licence,
            "download_date": args.download_date,
        }
        args.output_dir.mkdir(parents=True, exist_ok=True)
        replicates = []

        for seed in seeds:
            print(f"Starting experiment replicate with seed {seed}...", flush=True)
            result = run_recorded_experiment(
                args.csv_file,
                target_column=args.target,
                benign_label=args.benign_label,
                decisions_path=args.decisions,
                provenance=provenance,
                output_dir=args.output_dir / f"seed-{seed}",
                random_state=seed,
                n_estimators=args.n_estimators,
                max_benign_fpr=args.max_benign_fpr,
                group_columns=tuple(
                    item.strip() for item in args.group_columns.split(",") if item.strip()
                ),
                timestamp_column=args.timestamp_column,
            )
            record = result["summary"]
            selected_model = record["experiment"]["selected_model"]
            replicate = {
                "seed": seed,
                "run_id": result["run_id"],
                "selected_model": selected_model,
                "model_path": result["model_path"],
                "summary_path": result["summary_path"],
            }
            for metric, path in METRIC_PATHS.items():
                replicate[metric] = nested_value(record, path)
            replicate["selected_model_fit_seconds"] = record["experiment"]["validation_results"][selected_model]["fit_seconds"]
            replicates.append(replicate)

        summaries = {}
        for metric in METRIC_PATHS:
            values = [
                float(item[metric]) for item in replicates
                if item[metric] is not None
            ]
            if values:
                summaries[metric] = describe(values)
        fit_values = [float(item["selected_model_fit_seconds"]) for item in replicates]
        summaries["selected_model_fit_seconds"] = describe(fit_values)

        output = {
            "study": "sentinelai_seed_sensitivity_v1",
            "dataset": provenance,
            "split_design": (
                "Independent 70/15/15 stratified row splits for each seed. "
                "This estimates sensitivity to random row partitioning only; "
                "it does not establish capture/session or temporal independence."
            ),
            "seeds": seeds,
            "replicates": replicates,
            "summary_median_iqr": summaries,
            "interpretation_warning": (
                "Do not select a final model or make a resource-efficiency claim "
                "from this summary alone. Review every replicate's leakage audit, "
                "dataset provenance, class support and hardware context. Use a "
                "separate capture-aware/time-aware evaluation where dataset structure permits."
            ),
        }
        output_path = args.output_dir / "seed-sweep-summary.json"
        output_path.write_text(
            json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({
            "summary_file": str(output_path),
            "replicates_completed": len(replicates),
            "summary_median_iqr": summaries,
        }, indent=2, ensure_ascii=False))
        return 0
    except (DatasetValidationError, OSError, ValueError, KeyError) as error:
        print(f"Seed sweep stopped safely: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
