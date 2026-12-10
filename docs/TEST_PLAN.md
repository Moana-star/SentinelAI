# SentinelAI Test Plan and Verification Record

## 1. Automated software tests

The main CI workflow checks:
- Django system checks, production security checks and migration drift;
- Django API, authentication, upload, permission, worker and workflow tests;
- React production build;
- ML dataset validation, splitting, leakage-audit and explainability tests.

The frontend dependency workflow uses the committed lockfile with `npm ci`, runs `npm audit`, verifies the Vercel Blob upload SDK entry point and builds the frontend. It has read-only repository permissions. A backend security-audit job now runs `pip-audit` against backend requirements and Bandit against Django API/config code; its first result is pending.

## 2. Existing automated test coverage

Repository tests include:
- registration creates only the Research Evaluator role;
- registered account sign-in;
- duplicate email rejection;
- password-reset request, single-use reset token and generic response for unknown email;
- owner-scoped datasets, runs and alerts;
- evaluator read-only access;
- administrator-only dataset approval;
- cross-owner investigation rejection;
- CSV parsing, malformed row and duplicate-header checks;
- private Blob streaming validation worker behaviour;
- detection worker, metrics and explainability behaviour using test fixtures.

These are automated test results, not proof that a production email provider, production browser session or real uploaded dataset has been exercised.

## 3. Infrastructure verification — 8 December 2026

| Area | Evidence | Status |
|---|---|---|
| Vercel production | Deployment for commit `f505b1c5ddf949819e4340fed580407311b2c75e` reports READY | Verified |
| Neon connection and migrations | Production connection and migrations previously checked | Verified previously |
| Encrypted PostgreSQL backup | GitHub Actions run `47831758332`; AES-256 encrypted artifact and SHA-256 manifest uploaded | Passed |
| Isolated PostgreSQL restore | GitHub Actions run `48058430047`; checksum, decrypt, archive inspection, restore, 15 public tables and 23 migrations | Passed |
| Scheduled worker infrastructure | Run `47831554129`; secret/command checks succeeded; no pending datasets or queued runs | Infrastructure only |
| Private Blob store | Private, active, connected to SentinelAI; last observed object count 0 | Configured; no real object recovery |
| Blob canary recovery workflow | Run `48063471546`; encrypted backup and private-object restore both passed, with cleanup | Passed synthetic canary only |
| Production password-reset email | Gmail sender, username and App Password environment values were blank at last inspection | Not configured |
| Authenticated production lifecycle | No production dataset/run/alert lifecycle verified end to end | Pending |
| Independent penetration test | Not performed | Pending |

## 4. Machine-learning research evidence

The repository records two exploratory benchmark workflows:

- CICIDS2017 Friday-afternoon DDoS subset: 225,745 records; one false alert among 14,757 benign records at the validation-selected threshold. This is one scenario and does not establish capture/session/time independence or broad generalisation.
- UNSW-NB15 official test partition: 82,332 records; 1,655 false alerts among 37,000 benign records (4.473% FPR) at the validation-selected threshold. The validation false-positive cap did not transfer to the external test set.

Both runs used documented pinned source revisions and checksums, but remain exploratory and have not been independently audited or replicated. The metrics must not be described as live-network effectiveness or guaranteed detection. See the per-run records under `research/results/`.

The repeated-seed benchmark workflow `.github/workflows/sentinelai-repeated-benchmarks.yml` completed both datasets with seeds 42, 43 and 44. Each seed wrote a separate output directory; raw dataset CSVs were excluded from the artifacts. Full per-seed metrics and interpretation are recorded in `research/results/REPEATED-SEED-BENCHMARKS-20261208.md`.



### Controlled CICIDS2017 repeated-seed run — 8 December 2026

Workflow run `48063479464` completed the CICIDS2017 Friday DDoS subset for seeds 42, 43 and 44. All three runs and artifact upload passed. Final held-out macro-F1 values were 0.999880, 0.999880 and 0.999970. At the validation-selected binary alert thresholds, benign false alerts were 1/14,757, 3/14,734 and 9/14,627 (aggregate 13/44,118; 0.0295% FPR). The raw multiclass confusion-matrix false alerts were 3, 2 and 0 respectively. Mean macro-F1 was 0.999910. These very high results remain restricted to one subset and one splitting protocol; they do not establish independent capture/session/time generalisation. The result artifact is `sentinelai-cicids2017-repeated-seeds-48063479464` (ID `16170125084`).

### Controlled UNSW-NB15 repeated-seed run — 8 December 2026

Workflow run `48063479464` completed all three seeds and uploaded its artifact. Held-out macro-F1 values were 0.869262, 0.869797 and 0.880051 (mean 0.873037). At the validation-selected binary alert thresholds, benign false-positive rates were 4.4730%, 3.3243% and 4.2135%; the mean was 4.0036%. The selected model varied between XGBoost and Random Forest. The 1% validation target did not transfer to the official test partition. The raw multiclass classifier false-positive rates before the selected binary alert threshold were higher (25.97%, 26.00% and 23.39%).

## 5. Manual production tests still required

1. The private Blob recovery workflow passed run `48063471546`: authenticated upload/read-back, AES-256 backup, artifact transfer, restore, SHA-256 verification and canary cleanup. It tests a disposable synthetic canary, not existing user files.
2. Sign in as an authorised analyst and upload the included synthetic demonstration CSV. Verify private upload, authenticated finalize, validation report, checksum and download. Mark the dataset synthetic and do not report its model metrics as research results.
3. Verify a second user cannot list, download, update or investigate another user's records.
4. Have an authorised administrator review the synthetic dataset and approve it only after feature/leakage notes are recorded.
5. Queue one synthetic demonstration run and verify worker completion, stored model artifact, metrics, SHAP output, alerts, analyst review and audit history.
6. Configure production SMTP in Vercel, redeploy, request a password reset for a controlled test account, receive the email, complete reset and verify the token cannot be reused.
7. Confirm external evaluator access from an unaffiliated browser. Vercel SSO is now configured for preview deployments only; production is intended to be publicly reachable.
8. Complete an independent security review covering CSRF, CORS, rate limits, IDOR, role escalation, XSS, upload validation, private-file access, error handling and sensitive-data exposure.
9. Test responsive behaviour on representative mobile and desktop browsers.
10. Decide the repository licence and document dataset attribution and institutional/ethics requirements.

## 6. Research validity and performance checks

- Review duplicates and conflicting-label feature groups.
- Investigate identifiers, timestamps, capture/session/host overlap and target proxies.
- Repeat experiments with controlled seeds and record deviations.
- Preserve the official UNSW-NB15 test partition; do not tune thresholds on it.
- Investigate the UNSW external-test false-positive rate before making any false-alert-reduction claim.
- Measure median and 95th-percentile inference latency, throughput, peak memory and artifact size on documented hardware, with repeated trials.

## 7. Latest CI verification — 8 December 2026

The main CI run #365 passed for commit `c3573209b78dece2ce666fe659208bcf4d9b7aa7`: Django system checks, production security checks, migration drift, backend tests, ML tests, React production build, backend and ML dependency audits, and Bandit high-severity/high-confidence scanning. The latest CI run #371 passed for commit `076acb9cfddf353bf7436ebff4ada7b4f5ac3586`; all four jobs passed and Django reported 40 tests passing, including the new complete synthetic dataset-to-investigation integration test. See https://github.com/Moana-star/SentinelAI/actions/runs/48064786850. The dependency audit initially identified pytest 8.4.2 (`PYSEC-2026-1845`); backend requirements, ML test extras and ML requirements were upgraded to pytest 9.0.3 or later. The patched dependency audit and Bandit scan passed. The follow-up CI run #348 passed for commit `40b6af6a1d1943e60851f98e4ce9c1c610dba3ff`, including compilation of the private Blob recovery script and checks that the installed Python SDK exposes `put_blob`, `get_blob`, `head_blob` and `delete_blob`. The most recent main-branch CI run #354 also passed all three jobs (Django/security/migrations/backend tests, ML tests and React production build) for commit `4bb278a7cf5775e371d200c878e2016d221e3d84`: https://github.com/Moana-star/SentinelAI/actions/runs/48062221975.

The tightened frontend dependency audit run #14 passed: `npm ci` from the committed lockfile, `npm audit` reported 0 vulnerabilities, Vercel Blob `handleUpload` export check passed, and the production frontend build passed. Run: https://github.com/Moana-star/SentinelAI/actions/runs/48060949337

## 8. Evidence links
- Repeated-seed metrics and artifacts: https://github.com/Moana-star/SentinelAI/actions/runs/48063479464
- Private Blob canary recovery passed: https://github.com/Moana-star/SentinelAI/actions/runs/48063471546
- Controlled repeated-seed benchmark run: https://github.com/Moana-star/SentinelAI/actions/runs/48063479464
- Latest complete backend/ML/frontend/security CI: https://github.com/Moana-star/SentinelAI/actions/runs/48063859545

- Encrypted PostgreSQL backup: https://github.com/Moana-star/SentinelAI/actions/runs/47831758332
- Successful isolated database restore: https://github.com/Moana-star/SentinelAI/actions/runs/48058430047
- Scheduled worker infrastructure check: https://github.com/Moana-star/SentinelAI/actions/runs/47831554129
- Current Vercel production URL: https://https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app
- Repository: https://github.com/Moana-star/SentinelAI


The repository includes a manual workflow at `.github/workflows/sentinelai-repeated-benchmarks.yml`. It completed both CICIDS2017 Friday DDoS and UNSW-NB15 official-test experiments with fixed seeds 42, 43 and 44. Each seed wrote to a separate output directory; raw dataset CSVs were not included in uploaded artifacts. See `research/results/REPEATED-SEED-BENCHMARKS-20261208.md` and workflow run `48063479464`.

CICIDS2017 mean held-out macro-F1 was 0.999910; thresholded benign FPR across seeds was 0.0068%, 0.0204% and 0.0615%. UNSW-NB15 mean held-out macro-F1 was 0.873037; thresholded benign FPR was 4.4730%, 3.3243% and 4.2135%. The selected UNSW model varied between XGBoost and Random Forest. Treat seeds as repeated runs on the same source datasets, not independent external datasets or independent replications. The very high CICIDS2017 result still requires stronger capture/session/time leakage review; UNSW false-positive rates remain materially above the 1% validation target.
