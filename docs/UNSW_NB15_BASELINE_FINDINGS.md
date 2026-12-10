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

## Latest independent benchmark rerun

A second independent GitHub Actions run completed on the same pinned official partitions:

- **Workflow run:** `48543868613`
- **Experiment run:** `bec7dd5e-734fe664-20261210T121803964843Z`
- **Selected model:** XGBoost
- **Untouched external test:** 82,332 rows (37,000 benign; 45,332 attack)
- **Accuracy:** 87.50%; **macro F1:** 86.93%; **macro ROC-AUC:** 98.41%; **macro PR-AUC:** 98.82%.

The operational threshold selected only on validation was 0.86877. On the external test it produced 96.12% attack precision, 90.40% attack recall and a 4.47% benign false-positive rate (1,655 false alerts among 37,000 benign rows; about 447 per 10,000). The requested 1% cap was **not met**; validation FPR was 1.00%, so the external-test increase was 3.47 percentage points.

For clarity, the experiment also records ordinary argmax classification metrics separately from thresholded alert metrics. At the default argmax decision, the benign-class false-positive rate was 25.97% (9,608 / 37,000); this is not the operational threshold result in the table above. These metrics must not be conflated.

The benchmark artifact is retained in GitHub Actions artifact `sentinelai-unsw-nb15-48543868613` (14-day retention). The model is a research baseline, not a production-ready detector. Do not tune against this already-used external test; obtain a new independent validation/holdout and investigate distribution shift, calibration and capture/session leakage first.

## Dataset limitations

The artifact explicitly notes that feature-fingerprint grouping does not prove capture/session independence, that repeated feature vectors may represent legitimate repeated network behaviour, and that the benchmark reflects a laboratory collection environment rather than current live traffic. Timing measurements are run-specific and are not controlled deployment benchmarks.

**Status:** Recorded benchmark; external false-positive target not met; independent research review still required.
