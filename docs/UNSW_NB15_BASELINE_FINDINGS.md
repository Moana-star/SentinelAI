# SentinelAI benchmark findings — UNSW-NB15

**Run:** `bec7dd5e-734fe664-20261210T120322843132Z`  
**Recorded:** 2026-12-10  
**Purpose:** Document the actual GitHub Actions benchmark artifact. These are research results, not a production-performance claim.

## Dataset and split

- Official training partition: 175,341 rows; official test partition: 82,332 rows.
- Both partitions contain 45 columns and have no missing target labels.
- The recorded experiment excluded `id` (record identifier) and `attack_cat` (alternative attack-category label) from model features, with explicit rationales.
- Exact feature-vector overlaps with the official test partition were removed from training: 10,279 training rows removed.
- Final split: 140,344 training rows, 24,718 validation rows, and the untouched 82,332-row official test partition.
- Exact feature-vector overlap across train, validation and official test after filtering: zero.
- The leakage audit still found 93,710 repeated feature rows and conflicting-label feature groups (131 groups / 429 rows in the training partition; 6 groups / 14 rows in external test). These were retained within their respective partitions and flagged, not silently relabelled or deleted.

## Recorded model results

The selected candidate was XGBoost, chosen using validation macro-F1. The separate operational alert threshold was selected on validation data to maximise attack recall subject to a 1% benign false-positive-rate cap.

| Metric | Validation threshold selection | Untouched official test |
|---|---:|---:|
| Macro F1 (candidate-selection metric) | 94.45% | 86.93% |
| Attack precision at alert threshold | 99.45% | 96.12% |
| Attack recall at alert threshold | 87.64% | 90.40% |
| Benign false-positive rate at alert threshold | 1.00% | 4.47% |
| False alerts per 10,000 benign rows | 100 | 447 |

The official test partition therefore **did not meet the 1% false-positive-rate target**. The increase from validation to test is approximately 3.47 percentage points. The model still detected 90.40% of attack rows at the selected threshold, but it generated substantially more false alerts than the validation target allowed.

## Required interpretation and next steps

1. Do not tune the threshold against this already-used official test partition. Doing so would turn the test set into tuning data.
2. Investigate distribution shift, score calibration, feature stability and capture/session grouping using a new, separately approved validation dataset.
3. Obtain another independent holdout or a later-time/capture-based test before making claims about generalisation.
4. Report both attack recall and benign false-positive rate; do not present accuracy or macro-F1 alone as evidence of operational suitability.
5. Keep the model in research/evaluation status until the false-alert burden and external validity have been independently reviewed.

## Dataset limitations

The artifact explicitly notes that feature-fingerprint grouping does not prove capture/session independence, that repeated feature vectors may represent legitimate repeated network behaviour, and that the benchmark reflects a laboratory collection environment rather than current live traffic. Timing measurements are run-specific and are not controlled deployment benchmarks.

**Status:** Recorded benchmark; external false-positive target not met; independent research review still required.
