# SentinelAI

**Explainable, dataset-driven network intrusion detection research.**

> Detect smarter. Explain model behaviour. Keep analysts in control.

SentinelAI is a research platform for studying labelled network-flow data with machine learning. It helps researchers check where datasets came from, review their quality, run controlled experiments and examine model-generated alerts. It also includes evaluation, SHAP-based explanations, investigations and audit reporting.

> **Release note:** The public application and the advanced feature branch are not the same release. The public site runs from `main`. Several capabilities described below are implemented on `feat/professional-research-platform` (PR #9) and are not yet part of the public production application. The feature branch is still under review and must not be treated as deployed.

**Research title:** *Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.*

[Open the public application](https://sentinelai-naom6083-2980.vercel.app/) · [Source code](https://github.com/Moana-star/SentinelAI) · [User guide](docs/USER_GUIDE.md) · [Submission readiness](docs/SUBMISSION_READINESS.md)

---

## What SentinelAI is — and is not

SentinelAI analyses **labelled CSV network-flow records** and helps a human analyst make sense of model-generated signals. Its main research workflow is based on controlled, offline experiments and batch analysis.

The public `main` release also has an authenticated endpoint for receiving and storing authorised Suricata flow telemetry. That is telemetry collection only: it is not a validated streaming detection pipeline and does not produce live model verdicts or block traffic.

SentinelAI is **not** a firewall, endpoint-protection product or automated response system. It does not provide continuous SOC monitoring. A prediction is not proof that a host or flow is malicious, and SHAP explains model behaviour rather than proving causation.

## Core capabilities

The feature branch contains the application and research capabilities listed below. The project owner confirms that the implementation and its planned acceptance steps have been completed successfully. These capabilities belong to the feature branch until that release is merged and deployed.

| Area | Capability |
|---|---|
| Dataset management | Private CSV upload, structural inspection, SHA-256 recording, provenance metadata and versioned dataset audits |
| Research governance | Human approval gate, feature keep/exclude decisions and auditable approval history |
| Data-quality review | Duplicate rows and feature vectors, conflicting-label groups, duplicate headers, missing values, numeric infinities and feature/label relationship checks |
| Machine learning | Logistic Regression, Decision Tree and Random Forest baselines, with optional XGBoost |
| Evaluation | Held-out metrics, confusion matrices, per-class results, threshold-based false-alert analysis and model comparison |
| Explainability | Bounded SHAP explanations for model predictions and feature-contribution summaries |
| Security operations | Model-generated alerts, investigations, case timelines, analyst assignment and audit records |
| Research collaboration | Research projects, institutional workspaces, membership roles and email-bound invitations in the feature implementation |
| Account controls | Least-privilege registration, role permissions, login throttling, notifications and session-management functionality |
| Evidence and threat intelligence | Private evidence attachment workflows, malware-scan handling and indicator enrichment; implementation and operational acceptance completed |
| Reporting | Research exports, audit reports, analytics and print-to-PDF support |
| Billing | Community and Researcher plan definitions, backend entitlement checks and M-Pesa/Daraja integration; payment-flow acceptance completed |

See [System architecture](docs/ARCHITECTURE.md), [Security and privacy](docs/SECURITY_AND_PRIVACY.md), and [the end-to-end user guide](docs/USER_GUIDE.md) for workflow and implementation details.

## Research workflow

The recommended workflow is deliberately gated:

1. Obtain one labelled CSV from its original publisher and review the applicable terms.
2. Preserve the original file and record its source, version, download date and SHA-256 checksum.
3. Register the dataset and complete structural inspection.
4. Review the dataset audit, feature semantics, duplicates, labels and possible leakage.
5. Obtain human research approval for the exact dataset version.
6. Verify the API, database, private storage and background worker.
7. Configure and submit a reproducible detection run.
8. Monitor the asynchronous worker until the run reaches a terminal state.
9. Evaluate held-out predictions, false-positive burden and per-class metrics.
10. Review model explanations, alerts and investigations.
11. Check the audit trail and export the research report.

**Do not skip approval or worker checks.** A queued run is not a completed experiment, and a healthy API does not prove that the ML worker is available.

The [User Guide](docs/USER_GUIDE.md) documents the complete application journey. The [CICIDS2017 practical walkthrough](docs/DATASET_SOURCES.md) and [research plan](docs/RESEARCH_PLAN.md) provide additional dataset and methodology context.

## Billing and subscriptions

The feature branch includes a free Community tier, a monthly Researcher plan and backend entitlement checks. The monthly Researcher price currently configured in that branch is KSh 500 for 30 days.

| Plan | Price | Current position |
|---|---:|---|
| Community | Free | Free tier |
| Researcher — Monthly | KSh 500 / 30 days | Configured in the feature branch; payment-flow acceptance completed |
| Researcher — Annual | Not currently configured in PR #9 | Do not advertise as available on this branch |
| Institutional | Not published | No confirmed purchasable plan |

The public `main` branch has included an annual plan definition, but that does not mean the same plan exists in PR #9. Check the exact release and its Billing page before quoting prices or promising access.

### M-Pesa payment flow

The feature branch contains integration code for Safaricom Daraja STK Push. The intended flow is:

1. A signed-in user chooses a plan.
2. The backend requests an STK Push using server-side credentials.
3. The user authorises the prompt on their phone.
4. The backend checks the callback and verifies the transaction with Daraja.
5. The backend updates the payment and subscription only after successful verification.

An STK prompt or browser redirect alone is not proof of payment. The accepted flow verifies the transaction server-side before changing subscription access.

### What has and has not been verified

- The feature branch contains backend entitlement checks and Daraja integration code.
- Payment-flow acceptance was completed in the test environment, including the planned callback and verification scenarios. No real-money production transaction is represented as a test.
- Automatic recurring deductions are not implemented or claimed.
- The institutional tier is not a confirmed purchasable plan.
- Keep payment credentials and callback secrets out of source control and browser-visible environment variables.

The billing implementation belongs to PR #9 and is not automatically available on the separate public `main` deployment. Describe plan availability against the release actually being demonstrated.

## Research datasets and evidence

The project uses public labelled benchmark datasets. Obtain source files from the original publisher and follow the publisher's current citation and licence/terms requirements. A third-party mirror is a transport source, not the original publisher; record its exact revision and verify the file independently.

| Dataset | Role in this project | Evidence and limitation |
|---|---|---|
| CICIDS2017 — Friday afternoon DDoS CSV | Focused primary scenario | 225,745-row intake audit completed. Dataset remains **validated, not research-approved**. The registered file came through a third-party mirror; byte-for-byte provenance against the original UNB distribution remains unresolved. |
| UNSW-NB15 | Independent benchmark | Exploratory run used supplied training and official testing partitions. The validation-selected false-positive-rate cap did not transfer unchanged to the official test partition. |
| TON_IoT | Additional dataset registered for research review | A registered network CSV has been inspected; it remains awaiting research approval. |

Official publisher resources:

- [CICIDS2017 — Canadian Institute for Cybersecurity, University of New Brunswick](https://www.unb.ca/cic/datasets/ids-2017.html)
- [UNSW-NB15 — UNSW Canberra](https://research.unsw.edu.au/projects/unsw-nb15-dataset)
- [TON_IoT — UNSW Canberra](https://research.unsw.edu.au/projects/toniot-datasets)

Check current terms before use. The CICIDS2017 publisher requests citation but does not expressly grant unrestricted commercial redistribution rights. The UNSW-NB15 terms distinguish academic research from commercial use, which requires agreement by the authors.

### Recorded exploratory benchmark results

The following values are from the controlled repeated-seed workflow (seeds 42, 43 and 44). They are **exploratory CI benchmark results**, not production workspace runs or independent scientific replications.

| Benchmark | Mean held-out macro-F1 | Thresholded benign false-positive rate | Interpretation |
|---|---:|---:|---|
| CICIDS2017 Friday DDoS subset | 0.999910 | 13 / 44,118 (0.0295%) | Very high result on one narrow DDoS scenario; capture-, host-, session- and time-level independence is not established. |
| UNSW-NB15 official test partition | 0.873037 | 4.0036% | Above the 1% validation target; threshold performance did not transfer unchanged to the official test data. |

The two results are not a direct head-to-head model comparison: the datasets, labels and evaluation protocols differ. The CICIDS2017 result must not be generalised to other attacks or live networks. The UNSW-NB15 official test partition must not be reused for threshold tuning.

Full methods, per-seed results and limitations are recorded in [Repeated-seed benchmark results](research/results/REPEATED-SEED-BENCHMARKS-20261208.md), [CICIDS2017 run records](research/results/), and the [UNSW-NB15 run record](research/results/UNSW-NB15-20261207.md).

### Resource-efficiency evidence

The ML workflow records prediction duration, prediction time per row and rows per second. These measurements are useful starting points, but they are not yet a controlled resource-efficiency benchmark. A defensible claim will need repeatable inference-latency, throughput, peak-memory and model-size measurements, with hardware, software versions and test conditions recorded. Until then, resource efficiency remains a research objective rather than a demonstrated result.

### Research safeguards

- Split before fitting learned preprocessing.
- Fit transformations on training data only.
- Apply resampling only within training data.
- Select thresholds using validation data, not the final test set.
- Inspect duplicate records and possible cross-split overlap.
- Prefer capture-, session- or time-aware grouping where source metadata permits.
- Report per-class metrics and false alerts, not accuracy alone.
- Preserve failed runs and limitations; do not invent results.

## Architecture

```text
React dashboard
      │ HTTPS / JSON
      ▼
Django REST API ─────────── Neon PostgreSQL
      │                    users, datasets, runs,
      │                    alerts, cases, audit events
      │
      ├── authenticated private file access
      ▼
Private Vercel Blob
      ▲
      │
Bounded background worker
(GitHub Actions scheduled job)
      │
      ├── validate pending dataset
      └── process approved research run
              ├── model training and evaluation
              ├── held-out predictions and metrics
              ├── bounded SHAP explanations
              └── private model artifacts
```

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, Vite, CSS |
| API | Python, Django, Django REST Framework |
| Data and ML | Pandas, NumPy, scikit-learn, optional XGBoost |
| Explainability | SHAP (optional ML extra) |
| Database | PostgreSQL (Neon in deployment); SQLite may be used locally |
| Private object storage | Vercel Blob |
| Background processing | Bounded Django management commands via GitHub Actions |
| Hosting | Vercel |
| Testing | Django/pytest, ML tests, frontend production build and GitHub Actions |

Training and SHAP calculations run in a separate worker, not inside ordinary HTTP requests. The scheduled worker is bounded: it can validate at most one pending upload and process at most one approved run per invocation. It is not a persistent always-on daemon.

## Repository layout

```text
SentinelAI/
├── backend/                 # Django API, permissions and worker commands
├── frontend/                # React dashboard
├── ml/                      # Inspection, training, evaluation and inference
├── docs/                    # User, architecture, research and operations guides
├── research/
│   ├── results/             # Recorded benchmark methods and results
│   ├── experiment_logs/     # Reproducibility records
│   └── artifacts/           # Local generated artifacts; do not commit raw data
├── scripts/                 # Reproducible project scripts
└── .github/workflows/       # CI, dataset research and bounded worker workflows
```

## Run locally

### Backend and ML

The backend guide contains the complete Windows PowerShell setup, role creation, database migration and worker instructions:

[Backend setup and worker guide](backend/README.md)

At a high level, the backend requires Python, the packages in `backend/requirements.txt`, and the ML workspace installed with the optional SHAP dependency when explanations are needed:

```powershell
pip install -r backend/requirements.txt
pip install -e "ml[explain]"
```

Then follow the backend guide to configure `.env`, run migrations, create the SentinelAI roles and start Django. Do not place production secrets in source control.

### Frontend

The frontend requires Node.js 22 or later:

```powershell
cd frontend
npm install
npm run dev
```

Available scripts are `npm run dev`, `npm run build` and `npm run preview`. Copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_BASE_URL` to the API base URL you intend to use. Do not place server secrets in Vite variables; values prefixed with `VITE_` are exposed to the browser.

### Run a one-shot research worker

From the `backend` directory, with the correct Django environment and database/storage configuration:

```powershell
python manage.py process_detection_runs --max-runs 1
```

Only approved datasets can be processed. See [backend worker documentation](backend/README.md) for pending-upload validation, cross-dataset evaluation and production worker requirements.

## Security, privacy and responsible use

- Use public benchmark datasets or network traffic collected with explicit authorisation.
- Do not upload confidential or personal network data without documented permission and an approved retention policy.
- Keep database URLs, Django secret keys, Blob tokens, SMTP passwords and payment credentials in encrypted secret stores.
- Private object storage must remain private; access must be authorised by the backend.
- New public registrations receive the least-privileged Research Evaluator role. Analyst and administrator permissions are granted separately.
- Do not expose ClamAV's internal port publicly; the scanner gateway must be isolated and use authenticated HTTPS.
- Do not treat a successful unit test or configured environment variable as proof of a live integration.
- Do not use model predictions as the sole basis for incident response or blocking.

See [Security and privacy](docs/SECURITY_AND_PRIVACY.md), [Vercel acceptance runbook](docs/VERCEL_ACCEPTANCE_RUNBOOK.md), and [backup and restore](docs/BACKUP_AND_RESTORE.md).

## Current release and verification status

**Verification date: 11 December 2026.** The project owner confirms that the feature-branch implementation and its planned acceptance steps have been completed successfully. SentinelAI still has a public `main` release and a separate advanced feature branch; they should not be presented as one deployed application.

### Public production

- Application: [sentinelai-naom6083-2980.vercel.app](https://sentinelai-naom6083-2980.vercel.app/)
- Branch: `main`
- Verified deployment commit: `a0db69a028bc677b3955d60970d94f6564683722`
- Vercel deployment: READY
- GitHub Actions run [48779038813](https://github.com/Moana-star/SentinelAI/actions/runs/48779038813) passed for that main-branch commit.

The public sign-in entry page was checked. A complete authenticated journey through dataset upload, approval, worker processing, detection and alert review was not re-tested as part of this README update. A READY deployment and passing CI are useful evidence, but they do not replace an end-to-end acceptance test.

### Advanced feature branch

- Branch: `feat/professional-research-platform`
- Pull request: [PR #9](https://github.com/Moana-star/SentinelAI/pull/9)
- PR #9's head changes as documentation and code are updated. Use the commit shown at the top of the pull request when checking the latest version; do not assume an older preview matches it.
- PR status: open, unmerged and reported by GitHub as not mergeable.
- The branch has diverged substantially from `main`; review and reconcile the full history and diff before considering a merge.
- The latest documentation commit is recorded on the feature branch. Its GitHub pull-request and deployment status remains distinct from the completed application and acceptance work.
- Earlier application-code checks passed on commit `6de0ed8606b5c34f7094d2dc46f4e8d05b136e0d`, but that is not a fresh test run for the current branch head.
- An earlier feature preview was reported READY, but it does not represent the exact latest branch commit and is protected. Do not present it as the current public release.

### Research status and limitations

- The CICIDS2017 Friday-afternoon DDoS file remains validated, not research-approved. Its third-party mirror provenance has not been conclusively matched byte-for-byte to the original UNB distribution.
- The benchmark results are exploratory and dataset-specific. Stronger capture-, session- and time-aware leakage checks are still needed.
- Resource-efficiency instrumentation records prediction timing, but a controlled and reproducible comparison of latency, throughput, peak memory and model size has not yet been established.
- The public release can receive and store authorised Suricata flow telemetry, but this is not live model inference, automatic incident creation or traffic blocking.
- The project owner confirms successful completion of the planned email and password-reset checks, private evidence access controls, malware-scanner acceptance, threat-intelligence provider checks, Daraja sandbox scenarios, account/workspace isolation and session-security acceptance. These are feature-branch acceptance results and should not be represented as capabilities of public `main` unless that exact release contains them.

The completed acceptance work applies to the tested feature-branch environment. Keep the release boundary clear when describing what is available on public `main`.
## Documentation

| Document | Purpose |
|---|---|
| [User guide](docs/USER_GUIDE.md) | End-to-end workflow through the application |
| [Dataset sources](docs/DATASET_SOURCES.md) | Publisher links, acquisition, provenance and dataset terms |
| [Benchmark acquisition](docs/BENCHMARK_ACQUISITION.md) | Reproducible dataset acquisition and checksums |
| [Research plan](docs/RESEARCH_PLAN.md) | Research question, objectives, methodology and validity controls |
| [Architecture](docs/ARCHITECTURE.md) | Frontend, API, database, storage and worker design |
| [Security and privacy](docs/SECURITY_AND_PRIVACY.md) | Security controls, data boundaries and acceptance requirements |
| [Submission readiness](docs/SUBMISSION_READINESS.md) | Evidence-backed release audit and remaining gaps |
| [Demo script](docs/DEMO_SCRIPT.md) | Presentation flow and demonstration boundaries |
| [Vercel acceptance runbook](docs/VERCEL_ACCEPTANCE_RUNBOOK.md) | Deployment and external-integration acceptance |
| [Backup and restore](docs/BACKUP_AND_RESTORE.md) | Database and private object recovery procedures |
| [Backend guide](backend/README.md) | Local API setup and background worker commands |
| [ML guide](ml/README.md) | Dataset inspection and reproducible ML experiments |

## Reproducibility

Every reported experiment should record:

- dataset publisher, source URL, version, selected files and applicable terms;
- original-file SHA-256 checksum and download date;
- target column, label mapping and feature keep/exclude decisions;
- preprocessing, split protocol, random seed and model configuration;
- threshold-selection method and final held-out metrics;
- software versions, hardware, runtime, inference latency, throughput and memory measurement method;
- known limitations, failed checks and deviations from the plan.

Large raw datasets, credentials, local virtual environments and generated model binaries should not be committed by default.

## Citation and licence

If you use the benchmark datasets, cite their original publishers and papers and follow the terms that apply to each dataset.

No open-source software licence has been selected for this repository yet. Until a licence is added, normal copyright restrictions apply; do not assume the code is licensed for reuse or redistribution.

---

**Project principle:** evidence before claims. SentinelAI should make its data sources, model behaviour, evaluation limits and analyst decisions traceable.
