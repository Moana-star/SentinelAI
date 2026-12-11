# SentinelAI

**Explainable and resource-efficient machine-learning network intrusion detection.**

> Detect smarter. Explain every alert. Prioritise what matters.

SentinelAI is a research-led network intrusion detection project. It is intended to analyse labelled network-flow records, identify potentially malicious activity, explain model predictions, and help a human analyst review and document alerts.

**Research title:** Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.

## Start here: user and researcher guide

New users should follow the [SentinelAI end-to-end user guide](docs/USER_GUIDE.md). It explains where to obtain legitimate public CSV datasets from their original publishers, how to preserve provenance and checksums, and how to use every application page in the correct order—from Overview and dataset registration through research approval, worker checks, detection, evaluation, explainability, alert triage, investigations, analytics, audit history and report exports. It also explains Billing, plan entitlements and M-Pesa payment safety.

**Important:** Billing does not supply datasets. Download CICIDS2017, TON_IoT or UNSW-NB15 from the official publisher pages linked in the guide. A paid plan is not a substitute for dataset provenance, research approval or a verified ML worker. Start with one dataset and complete its review before registering another.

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

Local development may use SQLite where appropriate; the deployed application is configured for PostgreSQL. The production database connection and migrations have been verified separately from the ML benchmark workflows.

## Benchmark datasets and acquisition

- **Primary benchmark:** CICIDS2017, using the Friday afternoon DDoS labelled-flow CSV (225,745 rows). Checksum-pinned, duplicate-aware exploratory runs have completed. See the [initial CICIDS2017 run record](research/results/CICIDS2017-Friday-DDoS-20261207.md), the [latest rerun record](research/results/CICIDS2017-Friday-DDoS-20261207-rerun.md), and the [controlled repeated-seed results](research/results/REPEATED-SEED-BENCHMARKS-20261208.md).
- **Independent benchmark:** UNSW-NB15, using the supplied training and official testing partitions. The completed exploratory run preserves the official test partition, removes exact feature overlaps from the training side, performs group-aware train/validation splitting, and evaluates the official external test partition. See the [UNSW-NB15 run record](research/results/UNSW-NB15-20261207.md).

See [CICIDS2017 benchmark acquisition](docs/BENCHMARK_ACQUISITION.md). Both acquisition workflows pin source revisions and verify SHA-256 values. Raw benchmark files are not committed to Git; the UNSW workflow also excludes raw source CSVs from uploaded artifacts.

For the exploratory CICIDS2017 CI benchmark, the documented feature review excludes the exact duplicate `Fwd Header Length.1` field and scenario-sensitive `Destination Port` from that experiment's primary model; the source file is preserved unchanged. This experiment is separate from the production dataset registration, which remains unapproved and has not been modified by the intake audit. The official UNB page describes CICIDS2017 as publicly available for researchers and requests citation, but does not expressly state commercial-use or redistribution rights. UNSW grants free academic research use; commercial use requires agreement by the authors.

## Current platform capabilities

- Private CSV upload, structural inspection, provenance and checksum recording.
- Versioned dataset research audits for exact duplicate rows, feature-only duplicates and label conflicts, duplicate headers, numeric infinities and destination-port distributions; reports remain advisory and require human review.
- Human-reviewed dataset approval before experiments can be queued.
- Separate worker-driven model training, held-out inference and bounded SHAP explanations.
- Logistic Regression, Decision Tree and Random Forest baselines, with optional XGBoost.
- Alert review, analyst investigations and immutable application audit history.
- Owner-scoped records; Research Evaluators have read-only access and administrators control approval and role assignment.
- Model evaluation and comparison, ROC-AUC/PR-AUC where valid, per-class metrics, confusion matrices and throughput.
- Threat analytics, research-report exports, browser print-to-PDF reports and system-health checks.
- Administrator user/group management through Django admin.

See [Security and privacy requirements](docs/SECURITY_AND_PRIVACY.md) and [Production operations](docs/PRODUCTION_OPERATIONS.md).

## Research integrity

**Production CICIDS2017 intake audit — 9 December 2026:** the registered Friday-afternoon DDoS CSV was inspected in the production worker (audit version 2). All 225,745 rows were examined. The audit found 2,633 exact duplicate full rows and 2,633 repeated feature vectors, with zero conflicting-label duplicate rows or groups. `Fwd Header Length.1` exactly matched `Fwd Header Length` in all 225,745 rows. No numeric missing values were found; `Flow Bytes/s` and `Flow Packets/s` each contained 34 infinite values. `Destination Port` showed a strong scenario association: port 80 contained 128,024 DDoS and 8,927 BENIGN rows, while the most frequent ports 53 and 443 contained BENIGN rows only. The dataset remains **validated, not research-approved**. No feature was automatically removed and the audit did not train a model. These findings require documented feature handling and stronger capture/session/time-aware evaluation before a research run.

The CICIDS2017 Friday DDoS and UNSW-NB15 official-partition experiments have completed in GitHub Actions and are documented as exploratory run records. Neither is independently audited. CICIDS2017's unusually high scores must not be generalized beyond its single DDoS scenario; on UNSW-NB15, the validation false-positive cap did not transfer unchanged to the official test partition. These CI experiments are not production workspace registrations. We will not claim guaranteed protection or live-network effectiveness. Model predictions are decision-support signals; a human analyst must assess the surrounding evidence.

To reduce evaluation leakage:
- Split data before fitting preprocessing steps.
- Keep resampling confined to training data.
- Select thresholds using validation data, not the final test set.
- Check for duplicate or overlapping records across splits.
- Document the split strategy and dataset limitations.
- Report per-class performance as well as aggregate metrics.

## Account access and recovery

SentinelAI supports username/password sign-in, public account registration, and email-based password recovery. New registrations receive only the **Research Evaluator** role; analyst and administrator privileges must be granted separately by an authorised administrator. Passwords are validated with Django's configured password validators and stored using Django's password hashing.

Password reset uses Django's time-limited, single-use reset tokens. Configure the following secrets in the production hosting environment before enabling email recovery: `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, and `FRONTEND_BASE_URL`. Never commit SMTP credentials. The reset-request endpoint returns a generic response to avoid revealing whether an email address is registered.

Optional email verification is controlled by `REQUIRE_EMAIL_VERIFICATION=true`. When enabled, new accounts remain inactive until the user follows a time-limited verification link. The API also provides a generic resend-verification endpoint. Enable this setting only after SMTP delivery has been verified in the target environment.

Institution workspace invitations are email-bound, single-use and expire after seven days. Workspace owners and administrators can list, create and revoke invitations; the invited user must sign in with the matching active account email to accept. Invitation lifecycle actions are written to the audit trail.

Failed sign-in attempts are recorded using keyed fingerprints rather than raw usernames or IP addresses. Login requests are throttled, successful sign-ins are audited, and a changed network fingerprint creates a security notification. These signals are monitoring aids, not proof of account compromise.

See [Vercel deployment and acceptance runbook](docs/VERCEL_ACCEPTANCE_RUNBOOK.md) for preview environment variables, the authenticated ClamAV gateway, evidence purge testing, SMTP, VirusTotal, Daraja sandbox and two-account release acceptance.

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

**Current stage — connected research workflow:** authenticated dataset registry, research approval gate, reproducible ML experiment runner, separate background worker, private model artifact storage, held-out test-split prediction records, SHAP explanations, analyst review and audit trail are implemented and covered by CI.

The background worker is started separately from Django HTTP requests. The repository also includes a scheduled GitHub Actions runner that can validate one pending upload and process one approved run every 15 minutes after the production Neon, Django and Vercel Blob secrets are configured. Vercel continues to host the application and API; Railway is not used. See the [backend worker guide](backend/README.md) for the required GitHub environment secrets and verification steps.

For local one-shot worker execution:

```powershell
cd backend
python manage.py process_detection_runs --max-runs 1
```

Install the ML runtime and optional SHAP dependency with `pip install -e "ml[explain]"`. See the [backend worker guide](backend/README.md), [ML workspace guide](ml/README.md), [research plan](docs/RESEARCH_PLAN.md) and [architecture](docs/ARCHITECTURE.md).

**Research boundary:** one real CICIDS2017 Friday DDoS CSV has been processed and evaluated with feature-fingerprint group splitting; the result is recorded but remains subject to dataset-specific review. Both benchmark workflows completed against pinned source revisions; their run manifests and model artifacts are available as short-lived GitHub Actions artifacts. Synthetic CI fixtures verify software behaviour only. The benchmark runs are exploratory and are not yet registered as approved datasets in the production workspace. The worker's alerts are predictions on labelled benchmark records—not live network monitoring or automated blocking. Capture/session/time leakage review and independent replication are still required before publishing generalisation claims.

## Reproducibility

Each experiment records or should record:
- dataset name, source, version, and selected files;
- preprocessing and feature-selection configuration;
- split strategy and random seed;
- model type and hyperparameters;
- threshold-selection procedure;
- evaluation metrics and hardware/software environment.

Large datasets, credentials, local virtual environments, and generated model binaries should not be committed by default. See `.gitignore`.

## License

No open-source license has been selected yet. Until one is added, normal copyright restrictions apply.

## Production verification status — 8 December 2026

The application has a READY Vercel Production deployment, and the encrypted PostgreSQL backup has passed an isolated restore test. The private Vercel Blob recovery canary also passed: encrypted synthetic object backup, separate-path restore, SHA-256 verification and cleanup. The last observed Blob inventory was empty, so this does not prove recovery of existing user files. Backend and ML dependency audits plus high-severity Bandit scanning pass in CI. Production SMTP credentials are not yet configured, and a complete authenticated production dataset-to-alert workflow still requires a controlled smoke test.

Vercel SSO protection is now limited to preview deployments; the production `.vercel.app` address is configured for public evaluator access. Application accounts and server-side role permissions still control access to research records. Production HTTPS redirection and one-year HSTS are configured.

See:
- [System architecture](docs/ARCHITECTURE.md)
- [Security and privacy](docs/SECURITY_AND_PRIVACY.md)
- [Test plan and verification record](docs/TEST_PLAN.md)
- [Submission readiness](docs/SUBMISSION_READINESS.md)
- [Competition demonstration and judge Q&A](docs/DEMO_SCRIPT.md)
- [Competition submission brief](docs/COMPETITION_SUBMISSION.md)
- [Database backup and restore](docs/BACKUP_AND_RESTORE.md)

**Research boundary:** SentinelAI analyses labelled network-flow datasets and supports human analyst review. It is not a live network sensor or an automated blocking system. Synthetic demonstration data is for software testing only and must not be presented as benchmark evidence.


## Documentation map

- [User guide](docs/USER_GUIDE.md) — complete step-by-step journey through every application page, from account setup and CSV registration to alerts, investigations, reports and Billing.
- [Dataset sources and acquisition](docs/DATASET_SOURCES.md) — official CICIDS2017, TON_IoT and UNSW-NB15 publisher sources, download guidance, provenance, checksums and plan/payment clarification.
- [Research plan](docs/RESEARCH_PLAN.md) — research question, objectives, evaluation design and leakage controls.
- [Security and privacy](docs/SECURITY_AND_PRIVACY.md) — implemented controls, data-handling boundaries and outstanding operational verification.
- [Submission readiness](docs/SUBMISSION_READINESS.md) — evidence-backed release status, known limitations and remaining acceptance checks.

