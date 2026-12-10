# SentinelAI submission readiness

**Verification date:** 7 December 2026  
**Default branch:** `main`  
**Production source commit:** `f85942bd970566f9af99e8e4722b5413ab638077`  
**Implementation branch:** `work/professional-research-platform`  
**Pull request:** [#8 — Complete SentinelAI research platform and CICIDS2017 validation](https://github.com/Moana-star/SentinelAI/pull/8)

## Production state verified before this pull request

- Vercel production deployment for `main`: READY.
- Primary URL: https://https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app
- API health and PostgreSQL connection were previously verified.
- PostgreSQL/Neon production schema and migration workflow were verified on 4 December.
- Private Blob token, database connection, Django secret, secure-cookie and HTTPS settings are present in Vercel configuration.
- The current production deployment is still the earlier `main` commit until PR #8 passes checks and is merged.

## Real CICIDS2017 dataset acquisition

GitHub Actions successfully downloaded the checksum-pinned 77,123,859-byte CICIDS2017 Friday afternoon DDoS CSV and verified its SHA-256:

`6ff1580f5f81c0ae28a26f7631721018577f5f7c5e0feac28b795fcfe7b411ee`

The real dataset inspection completed successfully:

| Inspection | Result |
|---|---:|
| Rows | 225,745 |
| Columns | 79 |
| BENIGN | 97,718 |
| DDoS | 128,027 |
| Missing target labels | 0 |
| Missing feature values | 4 |
| Numeric infinite values | 64 |
| Duplicate source headers | 1 repeated field |

The repeated `Fwd Header Length` column is preserved as `Fwd Header Length.1`. Direct comparison of the pinned CSV found both columns identical in all 225,745 rows. The initial primary experiment excludes the duplicate field and `Destination Port` (scenario-sensitive endpoint context) with documented rationales. Infinite values are converted to missing values and imputed within the training-fitted preprocessing pipeline.

The initial real-data run successfully acquired and inspected the dataset. Its first model/SHAP attempt exposed an inference preprocessing bug: infinite values were cleaned in the training copy but not in the separate held-out SHAP input. The runner and production worker have been corrected to apply the same infinity handling before inference. The next benchmark run must pass before any model metrics are reported.

## Changes in PR #8 awaiting validation

- Owner-scoped data access and read-only Research Evaluator permissions.
- Administrator-only dataset approval/rejection with human review notes.
- Threat analytics, model comparison, reports/exports, activity notifications and system health.
- Administrator user and group management links.
- ROC-AUC, PR-AUC, per-class metrics, confusion matrices and throughput reporting.
- Optional XGBoost and bounded SHAP experiment integration.
- Duplicate-header-safe ingestion for the real CICIDS2017 CSV.
- Automated dataset acquisition, inspection and experiment workflow.

## Remaining blockers — do not describe as complete

1. **PR #8 validation and production release:** run Django, ML and React CI plus the real CICIDS2017 experiment; resolve all failures before merge.
2. **Gmail delivery:** Vercel contains the Gmail SMTP host/port/TLS settings, but `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL` are currently empty. Add the user's Gmail address and a Google App Password directly in Vercel's encrypted environment variables. Do not send the App Password in chat.
3. **Authenticated end-to-end testing:** verify registration, sign-in, password reset, dataset upload/finalization, validation, administrator approval, queueing, worker execution, SHAP, alerts, investigations, private files and audit history with real accounts.
4. **Persistent worker:** verify a continuously running worker service with failure recovery and observable heartbeat. Vercel frontend/API deployment alone does not prove the worker is running.
5. **Database operations:** configure and test Neon backups, point-in-time recovery and restoration.
6. **Independent dataset:** obtain and validate UNSW-NB15 separately. Do not claim cross-dataset generalisation until that experiment is completed.
7. **Leakage-aware validation:** the current stratified row split and leakage diagnostics do not by themselves establish capture/session independence. Review duplicate flows and capture/time effects; implement group-aware or temporal splits before publication claims.
8. **Research interpretation:** do not claim a measured false-positive reduction or resource-efficiency improvement until a baseline comparison and controlled hardware benchmark have been completed.

## Research scope

SentinelAI is an offline, labelled network-flow research and analyst decision-support platform. It does not monitor live network traffic or automatically block traffic. CI fixtures verify software behaviour only; only recorded, provenance-backed benchmark experiments can support research metrics.

**Current position:** production deployment and database foundations are verified; the first real CICIDS2017 file has been downloaded and inspected; the professional platform and ML improvements are under PR validation. Empirical results, Gmail delivery, persistent worker verification and final production release remain outstanding.
