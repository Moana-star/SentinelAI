# Security and Privacy Requirements

## Scope

SentinelAI is an offline research platform for labelled network-flow datasets and human-reviewed threat investigations. It is not a live packet-capture sensor, firewall or automated blocking system.

## Implemented controls

- Production startup requires a real `DJANGO_SECRET_KEY` and defaults to `DEBUG=False`.
- Configurable `ALLOWED_HOSTS`, CORS and CSRF trusted origins.
- Secure session and CSRF cookies when debug is disabled; content sniffing disabled; framing denied; same-origin referrer policy.
- Anonymous and authenticated API throttling.
- Private Vercel Blob storage for uploaded datasets and model artifacts; the application fails closed if the Blob token is missing on Vercel.
- File type/size checks, streaming SHA-256 and bounded CSV structural inspection.
- Dataset source metadata, schema review flags and human approval gates.
- Public registration grants only Research Evaluator; write operations require analyst or administrator access.
- Research Evaluators can inspect permitted records but cannot create, update or approve them.
- Dataset, run, alert, investigation and overview queries are scoped to the authenticated owner; Administrators can review all records.
- Investigation creation validates alert ownership.
- Dataset approval/rejection is Administrator-only, requires successful basic validation, and approval requires human feature/leakage review notes.
- Important changes create audit events; audit records are read-only through the API and Django admin.
- Password-reset requests use generic responses and Django time-limited single-use tokens.
- Raw benchmark files and trained model artifacts are excluded from Git.

## Production configuration and verification still required

- Set a valid Gmail SMTP account and Google App Password in Vercel for `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD`; set `DEFAULT_FROM_EMAIL` to the same authorised Gmail sender. The current Vercel environment listing shows these email values are empty, so delivery is not yet verified.
- Verify registration, login, logout, password-reset email delivery and reset-link completion with a real account.
- Verify the private Blob upload/finalize/download flow with an authenticated analyst.
- Configure the scheduled GitHub Actions worker with `SENTINELAI_DATABASE_URL`, `DJANGO_SECRET_KEY` and `BLOB_READ_WRITE_TOKEN` in the protected `SENTINELAI_DATABASE_URL` environment, then verify a successful manual run and scheduled execution. It is a bounded 15-minute job runner, not a persistent daemon. Vercel Functions do not provide a persistent worker process; do not run `--watch` inside the web/API function.
- The pre-release Neon snapshot is created. Configure the weekly encrypted PostgreSQL backup workflow secrets and complete a restore test into a new branch. Back up private Vercel Blob objects separately; a database dump alone is not full recovery.
- Enable HSTS only after the HTTPS proxy and domain behaviour are verified.
- Complete a deployed security test, including CSRF, CORS, rate limits, role escalation, object ownership and private storage access.
- Review dependency advisories and rotate credentials if any were ever exposed outside the secret manager.

Never paste Gmail App Passwords, database URLs, Django signing keys or Blob tokens into source code, public issues or chat. Enter them directly into the hosting provider's encrypted environment-variable manager.

## ML safety and interpretation

- A model prediction is not proof that a host or flow is malicious.
- SHAP explains model behaviour, not causality.
- The attack score is not probability-calibrated unless a separate calibration procedure is implemented and validated.
- Severity is a triage heuristic, not measured incident impact.
- Held-out benchmark alerts are not live network detections.
- Human analysts remain responsible for investigation outcomes.
- Do not introduce automated blocking or external network actions into the research MVP.

## Research ethics and data handling

- Use public benchmark datasets or data collected with explicit authorisation.
- Obtain institutional approval where required.
- Follow dataset terms and cite the original dataset and paper.
- Do not upload personal, confidential or institutional network data without documented permission.
- Treat uploaded files as untrusted data; never execute them.
- Define retention and deletion rules before admitting sensitive research data.
