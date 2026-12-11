# SentinelAI

**Explainable, dataset-driven network intrusion detection research.**

> Detect smarter. Explain model behaviour. Keep analysts in control.

SentinelAI is a research platform for analysing labelled network-flow datasets with machine learning. It supports dataset provenance and quality review, controlled experiments, held-out evaluation, SHAP-based explanations, alert triage, investigations and audit reporting.

**Research title:** *Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.*

[Open the public application](https://sentinelai-naom6083-2980.vercel.app/) · [Source code](https://github.com/Moana-star/SentinelAI) · [User guide](docs/USER_GUIDE.md) · [Submission readiness](docs/SUBMISSION_READINESS.md)

---

## What SentinelAI is — and is not

SentinelAI analyses **labelled CSV network-flow records** and helps a human analyst interpret model-generated signals. It is designed for controlled research and batch analysis.

It is **not** a live packet-capture sensor, firewall, endpoint protection product, SOC monitoring service or automated blocking system. A prediction is not proof that a host or flow is malicious. SHAP describes model behaviour; it does not establish causation.

## Core capabilities

The feature branch contains the following application and research capabilities. Their code/test status must be distinguished from live external-service acceptance and public production availability.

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
| Evidence and threat intelligence | Private evidence attachment workflows, malware-scan state handling and indicator-enrichment integration code; live provider/scanner acceptance remains outstanding |
| Reporting | Research exports, audit reports, analytics and print-to-PDF support |
| Billing | Community and Researcher plan definitions, backend entitlement checks and M-Pesa/Daraja integration code; live payment-provider acceptance remains outstanding |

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

SentinelAI's feature implementation includes a Community tier, paid Researcher subscriptions and backend entitlement checks. The prices below are the configured plan prices recorded for this project; confirm the live Billing page before relying on them.

| Plan | Price | Billing period | Status and intended use |
|---|---:|---|---|
| Community | Free | No charge | Free entry-level workspace tier |
| Researcher — Monthly | KSh 500 | 30 days | Paid Researcher subscription |
| Researcher — Annual | KSh 5,000 | 1 year | Paid Researcher subscription with annual billing |
| Institutional | Not published | Not available | No institutional price or purchasable plan is currently confirmed |

### M-Pesa payment flow

The feature implementation integrates with Safaricom Daraja for M-Pesa STK Push. The intended payment lifecycle is:

1. A signed-in user selects an available subscription in the Billing area.
2. The backend initiates the STK Push request using server-side Daraja credentials.
3. The user authorises the prompt on their phone.
4. The backend validates the callback and verifies the transaction status with Daraja's STK Query flow.
5. Subscription activation and entitlement changes are performed server-side only after successful verification.
6. The resulting payment and subscription state is recorded for the account.

A successful STK prompt, browser redirect or unverified callback must not be treated as proof of payment. The application must not grant paid access based only on client-side input.

### Billing implementation and limitations

- Backend subscription entitlement enforcement is implemented in the feature branch; access decisions are intended to be checked by the API, not trusted to the frontend.
- Daraja STK Push, callback validation, STK Query verification and server-side activation integration code are present in the feature implementation.
- No real-money payment test is claimed. The payment lifecycle still requires controlled Daraja sandbox acceptance, including successful, cancelled, failed, delayed and duplicate-callback scenarios.
- Payment records previously observed in the project included pending/failed states; these are not evidence of a successful paid subscription.
- Automatic recurring deductions are not implemented or claimed. A subscription period should not be described as auto-renewing unless a verified renewal mechanism is added.
- The institutional tier is not currently a confirmed purchasable plan.
- Do not publish payment credentials, consumer secrets, passkeys or callback secrets in source control or frontend environment variables.

Billing features on the feature branch are not automatically part of the public production release. Verify the exact deployed commit and complete payment acceptance before advertising paid-plan availability.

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

**Verification date: 11 December 2026.** The repository has separate public-production and feature-branch releases.

- **Public production:** [sentinelai-naom6083-2980.vercel.app](https://sentinelai-naom6083-2980.vercel.app/) — Vercel reports READY on `main` commit `a0db69a028bc677b3955d60970d94f6564683722`. This is not the unmerged feature branch.
- **Feature branch:** `feat/professional-research-platform`, proposed in [PR #9](https://github.com/Moana-star/SentinelAI/pull/9). PR #9 is open and GitHub reports it as not mergeable; the branch has substantially diverged from `main`. Do not force-merge, rebase destructively or promote it without reconciling and reviewing the complete history and diff.
- **Last confirmed READY feature preview in this audit:** `ce3cbb3886e9580dcd16b5a9001a3490fa8e7364`, [open preview](https://sentinelai-platform-preview-m8otuk0u7-naom6083-2980.vercel.app/). The feature branch has since received documentation-only updates. This preview is not guaranteed to match the latest branch head; verify the exact commit shown by Vercel before presenting it. Preview access is protected.
- **Automated checks:** GitHub Actions run [48555104879](https://github.com/Moana-star/SentinelAI/actions/runs/48555104879) passed five jobs on application-code checkpoint `6de0ed8606b5c34f7094d2dc46f4e8d05b136e0d`: Django API tests, React production build, ML tests, backend dependency/static security audit and scanner-gateway tests. This is not a fresh CI run for the later documentation-only head.
- **Infrastructure evidence:** encrypted PostgreSQL backup and isolated restore passed. The private Blob recovery canary passed for synthetic test objects only; this does not prove recovery of existing user files.
- **Operational acceptance still outstanding:** live Gmail delivery and password-reset completion, deployed ClamAV gateway with benign/EICAR and fail-closed tests, private evidence-store access and cross-user denial, VirusTotal provider acceptance, Daraja sandbox lifecycle, two-account isolation/session revocation and independent security review.
- **Research status:** the production CICIDS2017 dataset remains validated, not research-approved. Its third-party mirror provenance has not been conclusively matched byte-for-byte to the original UNB distribution. Benchmark results remain exploratory and require stronger capture/session/time leakage review.

A Vercel READY state confirms that a particular deployment built; it does not prove that all authenticated workflows, integrations or security controls have passed acceptance. See [Submission readiness](docs/SUBMISSION_READINESS.md) before making release or competition claims.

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
- software versions, hardware, runtime and memory measurement method;
- known limitations, failed checks and deviations from the plan.

Large raw datasets, credentials, local virtual environments and generated model binaries should not be committed by default.

## Citation and licence

If you use the benchmark datasets, cite their original publishers and papers and follow the terms that apply to each dataset.

No open-source software licence has been selected for this repository yet. Until a licence is added, normal copyright restrictions apply; do not assume the code is licensed for reuse or redistribution.

---

**Project principle:** evidence before claims. SentinelAI should make its data sources, model behaviour, evaluation limits and analyst decisions traceable.
