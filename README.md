# SentinelAI

**Explainable machine-learning research and analyst workflow for network intrusion detection.**

SentinelAI is a full-stack cybersecurity research platform for inspecting labelled network-flow datasets, running reproducible machine-learning experiments, reviewing model-generated alerts, and recording analyst decisions. It combines a React dashboard, Django REST API, PostgreSQL persistence, a Python ML workspace, private object storage, and bounded background jobs.

> **Research and operational boundary:** SentinelAI supports offline analysis of labelled flow data. Registered Suricata sensors can currently forward and persist authorised flow telemetry, but that telemetry is not yet passed through a validated streaming inference pipeline. SentinelAI is not a firewall, packet-capture engine, automated response system, or live threat-blocking service.

**Research title:** *Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.*

- **Repository:** [Moana-star/SentinelAI](https://github.com/Moana-star/SentinelAI)
- **Application:** [SentinelAI production URL](https://sentinelai-ruddy-pi.vercel.app)
- **Default branch:** `main`
- **Primary languages:** Python and JavaScript

## Project goals

The project investigates whether explainable and resource-conscious machine-learning methods can support network intrusion analysis while managing false security alerts. Its objectives are to:

1. Build a reproducible data inspection, preparation, training, and evaluation workflow.
2. Compare baseline classifiers on documented, labelled network-flow datasets.
3. Examine class imbalance, threshold selection, duplicate records, and potential feature leakage.
4. Provide bounded SHAP explanations for selected model predictions.
5. Present model outputs through an analyst workflow with review and audit history.
6. Measure detection quality and computational cost under documented experimental conditions.

## Capabilities

| Area | Current implementation |
|---|---|
| Dataset intake | Authenticated CSV registration, private storage, checksums, schema inspection, provenance, and validation reports |
| Research governance | Administrator approval gate and documented feature/leakage review |
| Data quality | Duplicate-row and feature-vector checks, conflicting-label checks, duplicate-header detection, numeric validity checks, and advisory feature-risk findings |
| Model experiments | Logistic Regression, Decision Tree, and Random Forest baselines; optional XGBoost |
| Evaluation | Held-out predictions, per-class metrics, confusion matrices, ROC-AUC/PR-AUC where valid, and throughput measurements |
| Explainability | Bounded SHAP explanations for selected held-out predictions |
| Analyst workflow | Alert review, investigations, report exports, and audit history |
| Access control | Django authentication, server-side role permissions, and owner-scoped workspace records |
| Background processing | Separate bounded worker commands and a scheduled GitHub Actions runner |
| Sensor integration | Registered-sensor ingestion for authorised Suricata EVE flow events; storage and deduplication only, not live inference |

Capabilities listed here describe repository implementation. Production configuration and end-to-end operation must be verified separately; see [submission readiness](docs/SUBMISSION_READINESS.md).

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

The web/API layer is separate from model training and scheduled processing. Vercel Functions are not used as persistent workers or packet collectors. See [system architecture](docs/ARCHITECTURE.md) for the component boundaries and deployment model.

## Research datasets and evidence

The repository contains documented exploratory workflows for:

- **CICIDS2017 — Friday-afternoon DDoS subset.** The experiment uses the labelled flow CSV and a documented feature review. Results are specific to this scenario; unusually high scores must not be generalised to other captures or live networks.
- **UNSW-NB15.** The workflow preserves the supplied official training and testing partitions and records external-test performance. The validation-selected false-positive target did not transfer unchanged to the official test partition.

Detailed metrics, source revisions, checksums, limitations, and interpretation are recorded in the [research results](research/results/). The [benchmark acquisition guide](docs/BENCHMARK_ACQUISITION.md) explains source handling.

**Research integrity:** these are exploratory benchmark experiments, not independent replications or proof of production effectiveness. Repeated seeds on the same source data do not establish independent generalisation. Capture-, host-, session-, and time-aware leakage analysis remains important. A model score is not a calibrated probability; SHAP describes model behaviour, not causality; and an alert is a decision-support signal that requires human review. Synthetic test fixtures verify software behaviour only and must never be reported as benchmark evidence.

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite, CSS |
| API | Python, Django, Django REST Framework |
| Machine learning | scikit-learn, Pandas, NumPy, optional XGBoost |
| Explainability | SHAP |
| Database | PostgreSQL; SQLite for suitable local development |
| Object storage | Private Vercel Blob integration |
| Deployment and jobs | Vercel, GitHub Actions |
| Quality and security checks | Django tests, ML tests, frontend production build, dependency audits, Bandit |

## Repository layout

```text
SentinelAI/
├── backend/                 # Django API, models, permissions, workers
├── frontend/                # React analyst dashboard
├── ml/                      # Data inspection, experiments, evaluation, tests
├── docs/                    # Architecture, operations, security, research guides
├── research/
│   ├── results/              # Experiment records and interpretation
│   ├── artifacts/            # Local generated artifacts; do not commit private data
│   └── experiment_logs/      # Local experiment outputs
├── scripts/                 # Operational and verification scripts
├── tools/                   # Sensor integration utilities
├── .github/workflows/       # CI, benchmark, and operational workflows
├── .env.example             # Safe local configuration template
└── README.md
```

## Getting started

Use the detailed setup guides rather than copying production settings into a local environment:

1. Review the [backend setup and worker guide](backend/README.md).
2. Follow the [frontend setup guide](frontend/README.md).
3. Install the ML workspace using [ml/README.md](ml/README.md).
4. Copy `.env.example` to a local environment file and replace development-only values. Never commit real credentials.
5. Run database migrations and automated tests before starting the application.

The ML workspace documents dataset inspection, feature decisions, experiment execution, and artifact handling. Large datasets and generated model files are intentionally kept out of Git.

## Documentation

| Document | Purpose |
|---|---|
| [System architecture](docs/ARCHITECTURE.md) | Components, data flow, workers, storage, and deployment |
| [Security and privacy](docs/SECURITY_AND_PRIVACY.md) | Security controls, data handling, and limitations |
| [Production operations](docs/PRODUCTION_OPERATIONS.md) | Hosting and operational procedures |
| [Submission readiness](docs/SUBMISSION_READINESS.md) | Verified state, evidence, and remaining checks |
| [Test plan](docs/TEST_PLAN.md) | Automated test coverage and verification records |
| [Research plan](docs/RESEARCH_PLAN.md) | Research objectives and methodology |
| [Dataset sources](docs/DATASET_SOURCES.md) | Dataset provenance and source references |
| [Benchmark acquisition](docs/BENCHMARK_ACQUISITION.md) | Reproducible benchmark download and verification |
| [Live network telemetry](docs/LIVE_NETWORK_TELEMETRY.md) | Registered sensor and Suricata forwarder setup |
| [Demo script](docs/DEMO_SCRIPT.md) | Demonstration flow and reviewer questions |
| [Competition submission brief](docs/COMPETITION_SUBMISSION.md) | Project summary and submission framing |
| [Backup and restore](docs/BACKUP_AND_RESTORE.md) | Database and private-object recovery procedures |

## Verification snapshot

**Repository CI:** the latest recorded full CI run for commit `cbfa936229f37141d5aadceb4e7b080840f0c0b1` completed successfully on 10 December 2026. The run covered backend security/dependency checks, Django API tests, ML data-validation tests, and the React production build. [View the run](https://github.com/Moana-star/SentinelAI/actions/runs/48561140777).

**Production deployment:** the existing Vercel production deployment is behind the current `main` commit. A deployment attempt for the newer revision was rejected because the Vercel account had reached its daily deployment quota. Therefore, the latest repository changes—including the registered-sensor ingestion integration—must not be assumed to be present in the live application until a new production deployment is confirmed.

**Remaining production checks:** a complete authenticated browser workflow, real production email delivery, cross-account isolation, and an approved-dataset run through persisted metrics, explanations, alerts, and audit history still require direct verification. See [submission readiness](docs/SUBMISSION_READINESS.md) for the current checklist.

## Security, privacy, and authorised use

- Use only public datasets under their applicable terms or network traffic collected with explicit authorisation.
- Do not monitor networks without permission.
- Keep database URLs, Django secret keys, SMTP credentials, payment credentials, Blob tokens, and sensor tokens in secret managers or encrypted environment settings.
- Do not commit private datasets, credentials, local environment files, or model artifacts.
- Treat uploaded files as untrusted input and keep evidence and dataset objects private.
- Do not interpret a model prediction as proof of malicious activity or as an instruction to block traffic.

Report security concerns privately through the repository owner's GitHub contact route. Do not publish secrets or sensitive production data in issues.

## Contributing

Bug reports, reproducible test cases, documentation improvements, and carefully scoped pull requests are welcome. Before proposing a model or data-pipeline change, include the dataset provenance, feature rationale, split strategy, random seed, and evaluation limitations. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

No open-source licence has been selected for this repository. Until the owner adds a licence, the source code remains subject to the default copyright terms; do not assume permission to reuse, redistribute, or commercially exploit it. Dataset terms are separate from the software's terms.

---

**SentinelAI — explainable network-flow analysis with research transparency and human-led review.**
