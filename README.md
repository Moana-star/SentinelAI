# SentinelAI

**Explainable and resource-efficient machine-learning network intrusion detection.**

> Detect smarter. Explain every alert. Prioritise what matters.

SentinelAI is a research-led network intrusion detection project. It is intended to analyse labelled network-flow records, identify potentially malicious activity, explain model predictions, and help a human analyst review and document alerts.

**Research title:** Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.

## Research question

Can an explainable, resource-efficient intrusion detection system reduce false security alerts while maintaining strong detection performance across different network intrusion datasets?

## Project objectives

1. Review relevant intrusion-detection, class-imbalance, threshold-selection, and explainable-AI research.
2. Build a reproducible data-processing and model-evaluation pipeline.
3. Compare suitable machine-learning baselines on public labelled network-flow datasets.
4. Investigate validation-based threshold selection and class-imbalance strategies to manage false alerts.
5. Provide per-prediction and global explanations using SHAP where technically appropriate.
6. Measure inference latency, throughput, and resource use on documented hardware.
7. Build a dashboard and analyst workflow that presents predictions as decision support, not proof of malicious activity.

## Planned technology

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, CSS |
| API/backend | Django, Django REST Framework |
| ML and data | Python, scikit-learn, XGBoost, Pandas, NumPy |
| Imbalance handling | imbalanced-learn |
| Explainability | SHAP |
| Database | PostgreSQL |
| Charts | Recharts |
| Testing | pytest, Django tests, Postman |
| Version control | Git and GitHub |

The first development stage will favour a lightweight local setup. SQLite may be used for early development; PostgreSQL is the planned application database.

## Planned datasets

- **Primary candidate:** CICIDS2017.
- **Independent evaluation candidate:** UNSW-NB15.

The project will use documented, labelled flow records and will not require downloading full packet captures for the initial experiments. Dataset licensing, provenance, selected files, feature definitions, and limitations must be recorded before experiments are reported.

## Planned system capabilities

- Dataset upload, validation, preview, and batch analysis.
- Threat detection results with predicted class, score, timestamp, and priority.
- Alert review and analyst investigation notes.
- SHAP-based explanations for supported model predictions.
- Evaluation reports with confusion matrices, per-class metrics, false-positive rate, and resource measurements.
- Audit records for important user and analyst actions.

## Research integrity

No performance figures in this repository should be treated as achieved until experiments have actually been run and independently checked. We will not fabricate metrics or claim that the system guarantees protection. Model predictions are decision-support signals; a human analyst must assess the surrounding evidence.

To reduce evaluation leakage:
- Split data before fitting preprocessing steps.
- Keep resampling confined to training data.
- Select thresholds using validation data, not the final test set.
- Check for duplicate or overlapping records across splits.
- Document the split strategy and dataset limitations.
- Report per-class performance as well as aggregate metrics.

## Safety and authorised use

Use public benchmark datasets or traffic collected in a controlled environment with explicit authorisation. Do not capture, inspect, or test networks without permission. The initial project does not automatically block traffic or execute defensive actions on external systems.

## Repository structure

```text
SentinelAI/
├── backend/          # Django REST API and application services
├── frontend/         # React dashboard
├── ml/               # Data preparation, training, evaluation, inference
├── docs/             # Research, architecture, security and user documentation
├── research/         # Experiment records, results, figures and references
├── scripts/          # Reproducible command-line entry points
└── .github/workflows # Continuous integration
```

## Development status

**Stage 0 — Foundation:** repository and research documentation.

The implementation will be added in small, testable stages. See [the research plan](docs/RESEARCH_PLAN.md) and [the architecture](docs/ARCHITECTURE.md).

## Reproducibility

When experiments are added, each run should record:
- dataset name, source, version, and selected files;
- preprocessing and feature-selection configuration;
- split strategy and random seed;
- model type and hyperparameters;
- threshold-selection procedure;
- evaluation metrics and hardware/software environment.

Large datasets, credentials, local virtual environments, and generated model binaries should not be committed by default. See `.gitignore`.

## License

No open-source license has been selected yet. Until one is added, normal copyright restrictions apply.
