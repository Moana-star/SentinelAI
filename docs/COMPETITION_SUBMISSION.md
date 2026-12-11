# SentinelAI — Competition Submission Brief

## Release identity and evidence boundary — 11 December 2026

The public production deployment is https://sentinelai-naom6083-2980.vercel.app on `main` commit `a0db69a028bc677b3955d60970d94f6564683722`. The last confirmed READY research-platform preview is https://sentinelai-platform-preview-mj62d2sfe-naom6083-2980.vercel.app on commit `10f66183c458e96003a0ea73b41b06cb97261f5f`; preview SSO is enabled. The newest documentation head `774ba835e5b7ea192ca0c487df0dcb3ccd038903` was still building at the last status check.

PR #9 is open and unmerged. Its branch is 260 commits ahead and 55 behind `main`, and GitHub reports it as not mergeable. Therefore this brief must not imply that every feature in PR #9 is present in the public production deployment. Use the public production app for judging and describe only capabilities verified in that deployment. Use the protected feature preview for authorised internal review. A READY deployment means Vercel completed its build; it is not evidence that every external integration or authenticated workflow passed acceptance.

SentinelAI is suitable to describe as a research/software prototype with explicit limitations. It is not certified as a production-ready live network protection service. The production CICIDS2017 intake dataset remains validated, not research-approved, and the benchmark evidence remains exploratory and dataset-specific.

## Project title

**SentinelAI: An Explainable AI Research Platform for Network Intrusion Detection**

## Short description

SentinelAI is a secure, explainable, dataset-driven network intrusion-detection research platform. It helps cybersecurity researchers validate labelled network-flow datasets, evaluate machine-learning models, inspect suspicious traffic records, understand model predictions through SHAP-based explanations, and document analyst investigations in an auditable workspace.

Unlike a black-box accuracy dashboard, SentinelAI connects dataset provenance, schema and leakage review, model evaluation, explainability, role-based review and audit history in one workflow. It is designed for controlled research and human-led analysis; it does not claim to monitor live networks or automatically block traffic.

## Problem

Network intrusion-detection research faces several connected challenges:
- labelled traffic datasets can contain identifiers, duplicate records, timestamps and scenario-specific features that inflate benchmark results;
- a high model score does not explain why a flow was classified as suspicious;
- researchers need to distinguish validation results from external test performance;
- detection outputs need traceable human review rather than unsupported automated incident claims;
- research files, model artifacts and audit records need controlled access and recovery procedures.

## Solution

SentinelAI provides a research workflow that:
1. accepts labelled CSV network-flow datasets and records provenance, checksums and schema findings;
2. applies structural validation and exposes potential leakage features for documented human review;
3. gates research approval behind authorised administrator review;
4. queues model evaluation for a bounded background worker;
5. persists evaluation metrics, held-out predictions, model artifacts and bounded SHAP explanations;
6. generates model-derived alerts for analyst triage and investigation;
7. records important workflow changes in an audit trail;
8. protects dataset files using private object storage and maintains separate encrypted database and object-recovery procedures.

## Technical architecture

- **Frontend:** React dashboard built with Vite.
- **API:** Django and Django REST Framework.
- **Authentication and permissions:** CSRF-protected session authentication, least-privilege public registration, server-side role permissions and owner-scoped records.
- **Database:** Neon PostgreSQL.
- **Private object storage:** Vercel Blob, with public object URLs disabled in the application storage adapter.
- **Background processing:** bounded GitHub Actions worker for pending dataset validation and approved detection runs.
- **Machine learning:** scikit-learn pipeline with optional XGBoost and SHAP explainability.
- **CI and recovery:** automated backend, ML and frontend tests; dependency/static security scans; encrypted PostgreSQL backup/isolated restore; private Blob canary recovery.

## Evidence and current benchmark limitations

The project has run controlled offline experiments on public benchmark data.

- **CICIDS2017 Friday DDoS subset:** repeated seeds 42, 43 and 44 completed. Final held-out macro-F1 values were approximately 0.999880, 0.999880 and 0.999970. At selected binary alert thresholds, benign false alerts were 1/14,757, 3/14,734 and 9/14,627 (aggregate 13/44,118; 0.0295% FPR). The raw multiclass confusion-matrix false alerts were 3, 2 and 0 respectively. This is one DDoS scenario and one splitting protocol; the unusually high scores require independent capture/session/host/time leakage review.
- **UNSW-NB15:** repeated seeds 42, 43 and 44 on the official test partition produced macro-F1 values 0.869262, 0.869797 and 0.880051 (mean 0.873037). At validation-selected thresholds, benign false-positive rates were 4.4730%, 3.3243% and 4.2135% (mean 4.0036%). The selected model varied between XGBoost and Random Forest. The 1% validation false-positive target did not transfer to the official test partition. The repeated-seed evidence is documented in `research/results/REPEATED-SEED-BENCHMARKS-20261208.md` and remains subject to the limitations above.

### Production dataset intake audit

On 9 December 2026, SentinelAI's version-2 research audit inspected the registered CICIDS2017 Friday-afternoon DDoS CSV in production. It examined 225,745 rows and found 2,633 exact duplicate full rows and 2,633 repeated feature vectors, with **zero conflicting-label duplicate rows or feature groups**. The `Fwd Header Length.1` column matched `Fwd Header Length` in all 225,745 rows. No numeric missing values were found, but `Flow Bytes/s` and `Flow Packets/s` each contained 34 infinite values.

The audit also found a strong `Destination Port`/label association: port 80 contained 128,024 DDoS and 8,927 BENIGN rows; the most frequent ports 53 and 443 contained BENIGN rows only. This raises a substantial scenario/capture-leakage concern for this single DDoS subset. The dataset remains **validated, not research-approved**. The audit did not remove features, approve the dataset or train a model. The next experiment must document removal of the exact duplicate header, handle non-finite values without test leakage, and compare performance with and without `Destination Port` using stronger capture/session/time-aware splits.

These results are research measurements on offline datasets. They are not evidence of live-network effectiveness, a guarantee of detection, or proof that all observations are independent.

## Security and reliability evidence

- Main CI passes Django system checks, production security checks, migration checks, backend tests, ML tests and React production build.
- pip-audit passes for backend and ML dependency sets after the vulnerable pytest 8.4.2 constraint was upgraded to pytest 9.0.3 or later.
- Bandit reports no high-severity, high-confidence findings in the scanned Django API/configuration code.
- Encrypted PostgreSQL backup and isolated restore passed checksum, decryption, archive and database verification.
- A private Vercel Blob canary passed upload, authenticated read-back, AES-256 encrypted backup, separate-path restore, SHA-256 verification and cleanup.
- Production HTTPS redirect and one-year HSTS are configured. Vercel SSO protects previews; production is configured for public evaluator access.

The Blob canary is not a full inventory backup of all user datasets. An independent penetration test and authenticated end-to-end production dataset lifecycle are not yet complete. Production SMTP password-reset delivery also remains unconfigured.

## Responsible-use boundary

SentinelAI is intended for public benchmark datasets or traffic collected with explicit authorisation. Researchers must follow dataset terms, cite source datasets and papers, obtain institutional approval where required, and avoid uploading personal or confidential traffic without documented permission.

A model prediction is a triage signal, not proof of malicious activity. SHAP explains model behaviour, not causality. Severity is a review heuristic, not measured incident impact. Human analysts remain responsible for investigation decisions.

## Demonstration

Use the repository's synthetic demonstration CSV for the software workflow only. Clearly label it as synthetic and do not present its results as scientific evidence.

See [Competition demonstration and judge Q&A](DEMO_SCRIPT.md) for the timed walkthrough and [Submission readiness](SUBMISSION_READINESS.md) for the latest verified state and outstanding work.
