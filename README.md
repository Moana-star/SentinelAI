# SentinelAI

**Making network-intrusion research more explainable, measurable, and accountable.**

SentinelAI is a cybersecurity research platform for examining labelled network-flow data, evaluating machine-learning models, understanding model decisions, and giving analysts a structured way to review alerts. It brings together a React interface, Django REST API, PostgreSQL, a Python machine-learning workspace, private object storage, and bounded background processing.

SentinelAI explores a practical question: **how can resource-efficient, explainable machine learning help security analysts identify suspicious network activity while making false alerts easier to measure, investigate, and challenge?**

[Open the SentinelAI evaluator preview](https://sentinelai-git-feature-guided-demo-presentation-naom6083-2980.vercel.app/) · [View the source code](https://github.com/Moana-star/SentinelAI) · [Read the submission-readiness report](docs/SUBMISSION_READINESS.md)

> **What SentinelAI does today:** it supports offline analysis of labelled flow datasets and human-led review of model outputs. Registered Suricata sensors can forward authorised flow telemetry for storage and deduplication. That telemetry is **not** currently processed by a validated streaming-inference pipeline. SentinelAI is not a firewall, packet-capture engine, automated response system, or live threat-blocking service.

---

## Why this project matters

Intrusion-detection models are often presented through a single accuracy score. That is not enough for a security analyst. Class imbalance, data leakage, changing network conditions, and false positives can make impressive benchmark numbers misleading.

SentinelAI approaches the problem as a research and analyst workflow rather than a model leaderboard. It is designed to make the steps around a prediction visible:

- where a dataset came from and how it was checked;
- which features were considered and what risks were identified;
- how an experiment was configured and evaluated;
- what the model predicted and how it behaved on held-out data;
- what explanation is available for a selected prediction; and
- how an analyst reviewed the resulting alert and recorded a decision.

The aim is not to replace security professionals. It is to give them clearer evidence, more reproducible experiments, and a structured way to question model-generated alerts.

## At a glance

| | |
|---|---|
| **Project** | SentinelAI |
| **Research area** | Explainable machine learning for network intrusion detection |
| **Research title** | *Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts* |
| **Application** | [SentinelAI evaluator preview](https://sentinelai-git-feature-guided-demo-presentation-naom6083-2980.vercel.app/) |
| **Repository** | [Moana-star/SentinelAI](https://github.com/Moana-star/SentinelAI) |
| **Primary languages** | Python and JavaScript |
| **Core stack** | React, Django REST Framework, PostgreSQL, scikit-learn, SHAP |
| **Deployment and automation** | Vercel and GitHub Actions |

## How the workflow fits together

1. **Register a dataset.** An authenticated user submits a CSV for private storage, checksum recording, schema inspection, provenance tracking, and validation.
2. **Inspect data quality.** Validation checks cover duplicate records and feature vectors, conflicting labels, duplicate headers, numeric validity, and advisory feature risks.
3. **Review before training.** Research governance includes an administrator approval gate and documented feature/leakage review. A validation result is not automatic approval.
4. **Run a controlled experiment.** Supported baseline models include Logistic Regression, Decision Tree, and Random Forest, with optional XGBoost.
5. **Evaluate beyond accuracy.** The workflow records held-out predictions, per-class metrics, confusion matrices, ROC-AUC and PR-AUC where valid, and throughput measurements.
6. **Inspect model behaviour.** Bounded SHAP explanations are available for selected held-out predictions.
7. **Review and record.** Analysts can review alerts, manage investigations, export reports, and retain an audit history of decisions.

## Implemented capabilities

| Area | What is implemented |
|---|---|
| Dataset intake | Authenticated CSV registration, private object storage, checksums, schema inspection, provenance, and validation reports |
| Data-quality review | Duplicate-row and feature-vector checks, conflicting-label checks, duplicate-header detection, numeric validity checks, and advisory feature-risk findings |
| Research governance | Administrator approval gate and documented feature/leakage review |
| Model experiments | Logistic Regression, Decision Tree, and Random Forest baselines; optional XGBoost |
| Model evaluation | Held-out predictions, per-class metrics, confusion matrices, ROC-AUC/PR-AUC where valid, and throughput measurements |
| Explainability | Bounded SHAP explanations for selected held-out predictions |
| Analyst workflow | Alert review, investigations, report exports, and audit history |
| Access control | Django authentication, server-side role permissions, and owner-scoped workspace records |
| Background processing | Separate bounded worker commands and a scheduled GitHub Actions runner |
| Sensor integration | Registered-sensor ingestion for authorised Suricata EVE flow events, with storage and deduplication; no live model inference |

These are repository-level capabilities. Their presence in the codebase should not be confused with proof that every workflow has been completed successfully in the deployed application. See the [submission-readiness report](docs/SUBMISSION_READINESS.md) for the verified state and outstanding checks.

## Research evidence

SentinelAI includes documented exploratory workflows for two established network-flow datasets. The results below are tied to their stated data splits and experimental conditions; they are not claims of production detection performance.

### CICIDS2017 — Friday-afternoon DDoS subset

- The documented subset contains 225,745 labelled flow records.
- At the validation-selected alert threshold, the reported held-out result included one false alert among 14,757 benign records (approximately 0.0068%).
- Repeated runs on the same source subset produced high scores, but repeated seeds do not provide independent evidence of generalisation.
- A subsequent data audit identified 2,633 exact duplicate rows, 34 infinite values in each of two rate features, a duplicated header, and a strong destination-port association that warrants further investigation.
- The dataset remains subject to feature, provenance, licence, and capture/session/time leakage review. The audited dataset was **validated, not approved**, and the audit did not automatically train a model.

### UNSW-NB15 — official train/test partitions

- The workflow preserves the supplied official training and testing partitions.
- The recorded external-test macro-F1 was 0.86926.
- At the validation-selected alert threshold, 1,655 of 37,000 benign test records were false alerts (approximately 4.473%).
- The validation-selected false-positive target did not transfer unchanged to the official test partition. This limitation is reported rather than hidden.

### How to interpret these results

These are exploratory benchmark experiments, not independent replications and not proof of effectiveness on unseen networks. A high score on one capture or scenario should not be generalised to other traffic. Stronger capture-, host-, session-, and time-aware evaluation remains important.

A model score is not automatically a calibrated probability. SHAP describes how a model behaves; it does not establish causality. An alert is a decision-support signal that requires human review. Synthetic fixtures are used to test software behaviour and must never be presented as benchmark evidence.

See [research results](research/results/), the [research plan](docs/RESEARCH_PLAN.md), and the [benchmark acquisition guide](docs/BENCHMARK_ACQUISITION.md) for methods, source details, and limitations.

## Architecture

```text
React dashboard
      |
      | HTTPS / JSON
      v
Django REST API -------- Registered Suricata sensor
      |                         |
      |                         | HTTPS + sensor token
      v                         v
Neon PostgreSQL <--------- Flow telemetry
      |
      +---- Private object storage
      |
      +---- Bounded background worker
                 |
                 +-- Dataset validation
                 +-- Approved research run
                 +-- Model evaluation
                 +-- Held-out predictions
                 +-- Bounded SHAP explanations
                 +-- Persisted alerts and audit events
```

The web/API layer is separate from model training and scheduled processing. Vercel Functions are not used as persistent workers or packet collectors. Registered sensor events are stored and deduplicated; they are not yet passed into a validated streaming model pipeline.

For component boundaries and deployment details, see [system architecture](docs/ARCHITECTURE.md).

## Technology

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite, CSS |
| API | Python, Django, Django REST Framework |
| Machine learning | scikit-learn, Pandas, NumPy, optional XGBoost |
| Explainability | SHAP |
| Database | PostgreSQL; SQLite for suitable local development |
| Object storage | Private Vercel Blob integration |
| Deployment and jobs | Vercel, GitHub Actions |
| Quality and security | Django tests, ML tests, frontend production build, dependency audits, Bandit |

## Repository structure

```text
SentinelAI/
├── .github/workflows/   # CI, benchmark, and operational workflows
├── api/                 # API integration and supporting code
├── backend/             # Django API, models, permissions, workers
├── docs/                # Architecture, operations, security, research guides
├── frontend/            # React analyst dashboard
├── ml/                  # Data inspection, experiments, evaluation, tests
├── research/
│   ├── results/         # Experiment records and interpretation
│   ├── artifacts/       # Local generated artifacts; do not commit private data
│   └── experiment_logs/ # Local experiment outputs
├── scripts/             # Operational and verification scripts
├── tools/               # Sensor integration utilities
├── .env.example         # Safe local configuration template
├── requirements.txt
└── README.md
```

## Run locally

Use the component-specific guides for complete setup instructions:

1. Review [backend setup](backend/README.md) and the worker guide.
2. Follow [frontend setup](frontend/README.md).
3. Set up the machine-learning workspace using [ml/README.md](ml/README.md).
4. Copy `.env.example` to a local environment file and provide appropriate development values.
5. Apply database migrations and run the automated tests before starting the application.

Never copy production credentials into a local file that may be committed. Large datasets, private uploads, and generated model files are intentionally excluded from Git.

## Verification and deployment status

The latest recorded full CI run for commit `cbfa936229f37141d5aadceb4e7b080840f0c0b1` completed successfully on 10 December 2026. It covered backend security and dependency checks, Django API tests, ML data-validation tests, and the React production build. [View the GitHub Actions run](https://github.com/Moana-star/SentinelAI/actions/runs/48561140777).

The stable evaluator preview is available at:

**[https://sentinelai-git-feature-guided-demo-presentation-naom6083-2980.vercel.app/](https://sentinelai-git-feature-guided-demo-presentation-naom6083-2980.vercel.app/)**

The separate production deployment was behind the latest `main` revision in the last recorded readiness check. A newer deployment attempt was rejected after the Vercel account reached its daily deployment quota. Do not assume that the newest repository changes are present in production until a deployment for the intended commit is confirmed as READY.

The following still require direct production verification: a complete authenticated browser journey, real password-reset email delivery, cross-account isolation, and an approved research-dataset run through persisted metrics, explanations, alerts, and audit history. The [submission-readiness report](docs/SUBMISSION_READINESS.md) records the evidence, deployment distinction, and remaining work.

## Documentation

| Guide | What it covers |
|---|---|
| [System architecture](docs/ARCHITECTURE.md) | Components, data flow, workers, storage, and deployment |
| [Security and privacy](docs/SECURITY_AND_PRIVACY.md) | Security controls, data handling, and limitations |
| [Production operations](docs/PRODUCTION_OPERATIONS.md) | Hosting and operational procedures |
| [Submission readiness](docs/SUBMISSION_READINESS.md) | Verified state, evidence, and outstanding checks |
| [Test plan](docs/TEST_PLAN.md) | Automated test coverage and verification records |
| [Research plan](docs/RESEARCH_PLAN.md) | Research objectives and methodology |
| [Dataset sources](docs/DATASET_SOURCES.md) | Dataset provenance and source references |
| [Benchmark acquisition](docs/BENCHMARK_ACQUISITION.md) | Reproducible benchmark download and verification |
| [Live network telemetry](docs/LIVE_NETWORK_TELEMETRY.md) | Registered sensor and Suricata forwarder setup |
| [Demo script](docs/DEMO_SCRIPT.md) | Demonstration flow and reviewer questions |
| [Competition submission brief](docs/COMPETITION_SUBMISSION.md) | Project summary and submission framing |
| [Backup and restore](docs/BACKUP_AND_RESTORE.md) | Database and private-object recovery procedures |

## Security, privacy, and responsible use

- Use public datasets only in accordance with their applicable terms, or use network traffic collected with explicit authorisation.
- Never monitor a network without permission.
- Treat uploaded files as untrusted input and keep datasets and evidence in private storage.
- Keep database URLs, Django secret keys, SMTP credentials, payment credentials, Blob tokens, and sensor tokens in encrypted environment settings or an appropriate secret manager.
- Never commit credentials, private datasets, local environment files, or private model artifacts.
- Do not treat a model prediction as proof of malicious activity or as an instruction to block traffic.

For security concerns, use the repository's [security policy](SECURITY.md) and report them privately rather than publishing secrets or sensitive production information in an issue.

## Contributing

Bug reports, reproducible test cases, documentation improvements, and carefully scoped pull requests are welcome. Changes to the data or model pipeline should document dataset provenance, feature rationale, split strategy, random seed, and evaluation limitations. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence and dataset terms

The repository is proprietary and does not currently grant an open-source software licence. See [LICENSE](LICENSE) for the project's viewing and evaluation terms. Third-party libraries, frameworks, and datasets remain subject to their own terms.

Public research availability does not automatically grant permission to redistribute a dataset or use it commercially. Dataset provenance and licence conditions must be checked independently; see [submission readiness](docs/SUBMISSION_READINESS.md).

---

**SentinelAI is built on a simple principle: a useful security model should be measurable, explainable, and open to human review.**
