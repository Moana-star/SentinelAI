# SentinelAI Research Protocol

**Study title:** Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.

**Status:** The protocol has been exercised through checksum-pinned CICIDS2017 and UNSW-NB15 GitHub Actions benchmark runs. These are exploratory CI experiments, not approved dataset registrations or detection runs in the production workspace. They have not been independently audited; results are recorded in the linked run manifests and result notes.

## 1. Scope and claims

SentinelAI is an offline, dataset-driven network-flow intrusion-detection research platform. It accepts documented CSV datasets, validates their structure, runs controlled model experiments, records alerts, and provides model explanations and an audit trail.

It is not a live packet-capture sensor, an automated firewall, or an automated traffic-blocking system. Results from a benchmark dataset must not be described as live-network performance.

## 2. Research questions

1. How accurately can selected machine-learning classifiers distinguish benign traffic from malicious traffic on the chosen benchmark?
2. What false-positive rate is observed, and how does it change between evaluated models under the same split and threshold policy?
3. Can SHAP explanations identify influential features for individual alerts and the model as a whole?
4. What training time, inference latency, throughput, memory use, and artifact size are required by each model?

## 3. Dataset provenance and admission

Before an experiment, record:

- Dataset title, publisher, official source URL, version/release date, access date, licence or usage terms.
- Original file names, file sizes, SHA-256 checksums, and any transformation performed.
- Capture period/environment, feature definitions, label column, class meanings, and known limitations.
- Whether the data is flow-level or packet-level, and whether multiple rows can originate from the same host, session, or capture window.

A dataset is not approved for research use until its provenance, label mapping, target column, and validation report have been reviewed. Do not infer that a file is CICIDS2017 merely from its filename.

## 4. Data preparation and leakage controls

1. Preserve an immutable copy of the original dataset and record its checksum.
2. Remove exact duplicate rows only under a documented rule; report the number removed.
3. Inspect missing values, infinite values, constant columns, invalid labels, and malformed numeric fields. Record every exclusion or imputation.
4. Remove identifiers or fields that directly reveal the label or encode post-event outcomes. Document excluded features.
5. Fit imputers, encoders, scalers, feature selectors, and any resampling method on training data only.
6. Prefer a capture-time, day, host, or session-aware split when the dataset provides those identifiers. Keep related flows together to reduce train/test leakage. If only a stratified random split is possible, state this limitation.
7. Freeze one split for all model comparisons and retain the split seed and row indices.
8. Use a validation set for model selection and threshold selection. Evaluate the final selected configuration once on the held-out test set.

Recommended initial split, where the dataset structure supports it: 70% training, 15% validation, 15% test. Change this only with a documented justification.

## 5. Model comparison

Use a simple baseline and at least two suitable tree-based or linear alternatives supported by the installed ML package. Keep preprocessing and data partitions consistent across comparisons.

For every run, persist:

- Model name/version and complete hyperparameter configuration.
- Dataset ID and checksum, feature list, target column, split method, and random seed.
- Training duration, evaluation duration, and artifact checksum.
- Class distribution before and after any balancing procedure.
- Decision threshold and the rationale for selecting it.

Do not compare models trained on different data partitions or different label definitions as if the comparison were controlled.

## 6. Evaluation metrics

Report metrics on the held-out test set, with class definitions and averaging method stated:

- Confusion matrix (TP, TN, FP, FN for binary evaluation).
- Precision, recall, F1-score, and support per class.
- Macro-F1 and weighted-F1 for multi-class or imbalanced evaluation.
- False-positive rate: FP / (FP + TN), where the denominator is non-zero.
- ROC-AUC and PR-AUC when the model provides suitable scores and the class definition supports them.
- Accuracy as a supplementary metric, not as the sole indicator.

Any claim that SentinelAI reduces false alerts must identify the baseline, test split, threshold policy, and absolute as well as relative change. No reduction claim is valid without a comparable baseline.

## 7. Explainability

Use SHAP with an explainer appropriate to the fitted model. Record the explainer type, background/reference sample strategy, feature names, and SHAP version.

For global explanations, report mean absolute SHAP values on a clearly identified evaluation sample. For individual alerts, retain the prediction, confidence/score, top contributing features, and whether each contribution pushes the prediction toward benign or attack.

SHAP values explain model behaviour; they do not establish causation or prove that a feature is malicious.

## 8. Resource-efficiency measurements

Measure each model under the same environment and test workload:

- Training wall-clock time.
- Median and 95th-percentile inference latency.
- Throughput in records per second.
- Peak process memory (RSS) during training and inference.
- Serialized model-artifact size.
- Hardware, operating system, Python and dependency versions.

Repeat timing measurements where feasible and report the number of repetitions. Avoid presenting a single noisy timing sample as a stable performance result.

## 9. Reproducibility and auditability

Each experiment should be traceable to an approved dataset record, dataset checksum, model configuration, code revision, random seed, and stored artifact. Preserve validation reports, run summaries, alert explanations, and audit events.

Record failed and cancelled runs as well as successful runs. Never silently overwrite a prior experiment or manually edit measured metrics.

## 10. Controlled repeatability plan\n\nThe repository includes a manual workflow at `.github/workflows/sentinelai-repeated-benchmarks.yml`. It repeats the reviewed CICIDS2017 Friday DDoS experiment and the UNSW-NB15 training/official-test experiment with fixed seeds 42, 43 and 44. Each seed writes to a separate output directory; raw dataset CSVs are not included in uploaded artifacts.\n\nDo not describe results as stable or repeatable until all six runs complete. Compare selected model, threshold, class-wise metrics, false-positive rate, confusion matrix, throughput, peak memory and SHAP sample. Report the mean, standard deviation and range across seeds where a statistic is meaningful. Treat the seeds as repeated runs on the same source datasets, not as independent external datasets or independent replications. Preserve any failed runs and investigate material differences rather than silently discarding them.\n\nThe repeated workflow does not replace capture-, host-, session- or temporal-independence review. The current feature-fingerprint grouping is a limited duplicate-control measure, not a proof that observations are independent.\n\n## 11. Results register

Populate this table only from completed, reproducible test runs.

| Dataset/version | Model | Test split | Precision | Recall | F1 | False-positive rate | Training time | Inference latency | Peak memory |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| CICIDS2017 Friday DDoS subset (exploratory CI run) | XGBoost | Grouped 15% held-out test | 99.9948% attack precision at selected threshold | 99.9948% attack recall at selected threshold | 99.9948% attack F1 at selected threshold | 0.0068% benign FPR at selected threshold (1/14,757) | 2.58 s fit (single run) | 1.71 µs/row (single run) | 1,223 MB process peak RSS |
| UNSW-NB15 official partitions (exploratory CI run) | XGBoost | Official 82,332-row test partition | 96.12% attack precision at selected threshold | 90.40% attack recall at selected threshold | 93.17% attack F1 at selected threshold | 4.473% benign FPR at selected threshold (1,655/37,000) | See run artifact | 3.59 µs/row (single run) | 975 MB process peak RSS |

These figures are single-run CI observations, not controlled deployment benchmarks. The CICIDS2017 result is specific to one DDoS scenario and remains vulnerable to capture/session/time interpretation limits. On UNSW-NB15, the selected threshold's benign FPR rose above the 1% validation cap on the official test partition. See [CICIDS2017 rerun](../research/results/CICIDS2017-Friday-DDoS-20261207-rerun.md) and [UNSW-NB15 run record](../research/results/UNSW-NB15-20261207.md). These results are exploratory, not independently audited, and not production-performance claims.

## 11. Limitations to disclose

- Benchmark datasets may not represent current operational networks or local traffic distributions.
- Dataset label errors, class imbalance, feature leakage, and capture artefacts can distort results.
- Offline classification does not establish real-time detection capability.
- SHAP explanations describe the fitted model, not causal attack mechanisms.
- Resource measurements depend on hardware, software versions, and workload.
- A reduction in false positives on one benchmark does not guarantee the same reduction in deployment.

## 12. Examiner demonstration checklist

- Show dataset provenance, checksum, validation report, label mapping, and approval state.
- Explain the train/validation/test split and leakage controls.
- Run a documented experiment and show its configuration and status.
- Display the actual confusion matrix and metrics from the held-out test set.
- Open an alert and inspect its stored SHAP explanation.
- Show resource measurements and model artifact metadata.
- Trace dataset admission, experiment execution, alert review, and audit events.
- Clearly state that the platform is offline and does not block network traffic.
