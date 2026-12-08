# Controlled repeated-seed benchmark record — 8 December 2026

**Workflow:** https://github.com/Moana-star/SentinelAI/actions/runs/48063479464  
**Seeds:** 42, 43 and 44  
**Source revision:** CICIDS2017 pinned snapshot and UNSW-NB15 pinned mirror/official partitions  
**Artifact retention:** GitHub Actions artifacts expire 7 January 2027  
**Raw CSVs:** not included in the uploaded artifacts

This record summarises the output emitted by the completed repeated-seed workflow. The JSON summaries and model files are preserved in the run artifacts.

## CICIDS2017 — Friday afternoon DDoS subset

| Seed | Selected model | Held-out macro-F1 | Threshold | Thresholded benign false alerts | Thresholded benign FPR |
|---:|---|---:|---:|---:|---:|
| 42 | See per-run JSON artifact | 0.999880 | 0.612656 | 1 / 14,757 | 0.0068% |
| 43 | See per-run JSON artifact | 0.999880 | 0.292324 | 3 / 14,734 | 0.0204% |
| 44 | See per-run JSON artifact | 0.999970 | 0.025255 | 9 / 14,627 | 0.0615% |

- Mean held-out macro-F1: **0.999910**.
- Aggregate thresholded benign false alerts: **13 / 44,118** (0.0295%).
- The raw multiclass prediction confusion-matrix false alerts on benign records were 3, 2 and 0 respectively; those are distinct from the thresholded binary-alert counts in the table.
- The dataset is one DDoS scenario from one source. The very high metrics are not evidence of broad attack coverage or live-network effectiveness.
- Fingerprint grouping and the current split do not establish capture-, host-, session- or temporal independence. Independent leakage review remains a prerequisite before presenting this as a scientific performance claim.

Artifact: sentinelai-cicids2017-repeated-seeds-48063479464 (ID 16170125084).

## UNSW-NB15 — official training and test partitions

| Seed | Selected model | Held-out macro-F1 | Selected alert threshold | Thresholded benign false alerts | Thresholded benign FPR |
|---:|---|---:|---:|---:|---:|
| 42 | XGBoost | 0.869262 | 0.868769 | 1,655 / 37,000 | 4.4730% |
| 43 | XGBoost | 0.869797 | 0.890556 | 1,230 / 37,000 | 3.3243% |
| 44 | Random Forest | 0.880051 | 0.809517 | 1,559 / 37,000 | 4.2135% |

- Mean held-out macro-F1: **0.873037** (range 0.869262–0.880051).
- Mean thresholded benign false-positive rate: **4.0036%** (range 3.3243%–4.4730%).
- Thresholded attack F1 values were 0.931701, 0.933288 and 0.929637.
- The raw multiclass prediction benign false-positive rates before the selected binary alert threshold were 25.97%, 26.00% and 23.39%. The selected thresholds reduced these rates, but they remained materially above the 1% validation target.
- The selected model varied across seeds. This is useful evidence that model selection and threshold performance are not invariant to the split seed.
- The official external test partition was preserved and not used for threshold tuning. The results still require investigation of class imbalance, feature semantics, split independence and possible source/capture/session overlap.

Artifact: sentinelai-unsw-nb15-repeated-seeds-48063479464 (ID 16169995151).

## Interpretation

The repeated experiments establish that the benchmark pipeline runs successfully with fixed seeds and preserves separate artifacts. They do **not** constitute three independent datasets, three independent scientific replications, or evidence of deployment performance.

The UNSW-NB15 results reinforce the need to prioritise false-positive reduction and threshold stability rather than reporting macro-F1 alone. SentinelAI should expose the selected threshold, class-specific results and false-alert burden together.

The CICIDS2017 results are exceptionally high on this narrow subset and should be treated cautiously until a stronger capture/session/time split or independent external dataset validates them.

## Recommended next research steps

1. Audit duplicates and conflicting labels across all features and source partitions.
2. Inspect capture/session/host/time identifiers and determine whether train/validation/test splits share source-level context.
3. Re-evaluate with capture-, session- or time-grouped partitions where metadata allow.
4. Preserve the official UNSW test partition; perform threshold selection only on training/validation data.
5. Report class-wise precision/recall, PR-AUC, thresholded false-positive rate and false alerts per 10,000 benign records.
6. Repeat with additional independent datasets and documented hardware/runtime measurements.
