# SentinelAI Research Plan

## 1. Working title

Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.

## 2. Background and problem

Network intrusion detection systems can generate large numbers of alerts. False positives consume analyst time, while missed attacks can leave malicious activity undetected. Machine-learning systems introduce further concerns: class imbalance, dataset shift, opaque predictions, evaluation leakage, and computational cost.

This project will investigate whether a carefully evaluated ML pipeline can reduce false security alerts while retaining useful detection performance and providing explanations that support human review.

## 3. Research question

Can an explainable, resource-efficient intrusion detection system reduce false security alerts while maintaining strong detection performance across different network intrusion datasets?

## 4. Objectives

1. Review existing work on ML-based network intrusion detection, false-positive reduction, class imbalance, explainability, and efficient inference.
2. Inspect and document selected public benchmark datasets.
3. Implement reproducible preprocessing and leakage-aware data splitting.
4. Establish baseline classifiers and compare their performance.
5. Evaluate validation-based threshold selection and class-imbalance strategies.
6. Integrate suitable explanations for model outputs.
7. Measure latency, throughput, and memory use under documented conditions.
8. Build a web application for batch analysis, alert review, investigation, and evaluation reporting.

## 5. Candidate datasets

- CICIDS2017: primary candidate dataset.
- UNSW-NB15: independent evaluation candidate.

The exact dataset versions, source URLs, licences, selected files, feature schemas, label mappings, and limitations must be verified and documented before use. Start with labelled CSV flow records where available; do not download packet captures unless a justified experiment requires them.

## 6. Experimental design

### Candidate models

- Logistic Regression
- Decision Tree
- Random Forest
- XGBoost, subject to installation and hardware feasibility
- Isolation Forest as an optional anomaly-detection comparison

### Candidate interventions

- Baseline model with default decision threshold.
- Validation-set threshold selection.
- Training-only class-imbalance handling, such as class weights or a justified resampling method.
- Combined configuration selected using validation evidence.

### Metrics

- Precision, recall, and F1-score.
- Macro F1 and per-class results.
- False-positive rate.
- Precision-recall AUC where appropriate.
- Confusion matrix.
- False alerts per 10,000 benign records.
- Training time, inference latency and throughput (records/second).
- Process resident-set-size (RSS) snapshots during fitting and inference, with hardware and measurement method stated. These snapshots are not peak-memory measurements.
- Repeated-run variability: at least five documented random seeds on the same hardware, reporting median and interquartile range for timing and resource metrics.

Accuracy alone is insufficient, particularly where classes are imbalanced.

## 7. Leakage and validity controls

- Separate training, validation, and final test data before fitting preprocessing.
- Fit scalers, encoders, feature selectors, and other learned transformations on training data only.
- Apply resampling only to training data.
- Tune thresholds and hyperparameters using training/validation procedures, never the final test set.
- Investigate duplicate records and possible overlap between partitions.
- Prefer time-aware or capture-aware splitting where dataset structure permits; document when it does not.
- Keep an independent dataset evaluation separate from model selection.
- Record random seeds, package versions, hardware, and configuration.
- Repeat model comparisons across at least five seeds; keep the final test set untouched by model selection and report median/interquartile range for resource measures.
- Treat process RSS snapshots and one-off timings as descriptive diagnostics, not proof of peak memory or deployment efficiency.

## 8. Explainability

SHAP will be evaluated for global feature importance and individual prediction explanations. Explanations describe how model inputs contribute to a model output; they do not establish causality or prove that an event is malicious. The interface must communicate this limitation.

## 9. Research contribution to investigate

The intended contribution is an experimentally evaluated combination of:
- validation-driven false-alert management;
- interpretable per-event model explanations;
- measured resource efficiency;
- evaluation across more than one benchmark dataset.

This is a proposed contribution, not a novelty claim. The literature review must establish the precise gap before any originality claim is made.

## 10. Ethical and operational boundaries

Use public datasets or explicitly authorised controlled traffic. Do not perform unauthorised scanning, packet capture, or intrusion testing. Predictions must remain advisory and subject to human review. The MVP will not automatically block network traffic.

## 11. Reporting rule

All reported results must come from reproducible runs. Empty result tables or clearly labelled pending experiments are preferable to invented values. Report limitations, failed experiments, and trade-offs as well as favourable findings.
