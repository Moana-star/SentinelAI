# Security and Privacy Requirements

## Scope and security boundary

SentinelAI is an offline, dataset-driven research platform for labelled network-flow records and human-reviewed investigations. It is not a live packet-capture sensor, firewall, SOC monitoring service or automated blocking system.

## Implemented controls in the repository

- Production startup requires a non-placeholder `DJANGO_SECRET_KEY` and defaults to `DEBUG=False`.
- Production HTTPS redirection is enabled. One-year HSTS (`31536000` seconds) and `includeSubDomains` are configured for the production deployment; HSTS preload is not enabled.
- Configurable host, CORS and CSRF trusted-origin controls; secure session/CSRF cookie settings when debug is disabled.
- Django CSRF middleware, clickjacking protection, content-type sniffing protection and referrer-policy controls.
- Anonymous and authenticated API throttling.
- Private Vercel Blob storage; public object URLs are disabled in the Django storage adapter. Application views must authorize access before serving private files.
- Upload extension/content-type/size checks, streaming SHA-256, bounded CSV parsing and schema inspection.
- Dataset provenance, schema-review findings and an explicit administrator research-approval gate.
- Public registration grants only the Research Evaluator role. Write operations require analyst or administrator permissions.
- Owner-scoped dataset, run, alert, investigation and overview queries; administrator access is separately controlled.
- Investigation creation validates that the selected alert belongs to the requesting user unless the user has administrator access.
- Dataset approval/rejection is administrator-only. Approval requires structural validation and human feature/leakage review notes.
- Important application changes create audit events; the audit API is read-only.
- Password-reset requests use generic responses and Django time-limited, single-use reset tokens.
- Secrets are expected in hosting/GitHub encrypted secret stores, not source code.

These are implementation controls and repository tests, not a substitute for an independent penetration test.

## Verified infrastructure evidence — 8 December 2026

- Production Neon PostgreSQL connection and migrations were verified previously.
- An encrypted PostgreSQL custom-format backup completed successfully; its SHA-256 manifest was verified.
- A separate isolated Neon branch restore from the encrypted GitHub artifact passed checksum verification, GPG decryption, archive inspection, restore, and post-restore checks (15 public tables and 23 Django migration records). The production database was not overwritten.
- The scheduled worker successfully executed its configuration/command checks, but there were no pending datasets or queued detection runs to process.
- The Vercel Blob store is configured as **private** and connected to the SentinelAI project. Its last observed inventory was zero objects; therefore no production dataset object has yet been recovered.
- A manual GitHub Actions workflow, `.github/workflows/sentinelai-blob-recovery-verify.yml`, and a disposable synthetic canary script were added to test private upload, authenticated read-back, AES-256 encrypted backup, artifact transfer, restore, checksum verification and cleanup. This workflow must be manually dispatched and pass before Blob recovery can be marked verified. It tests a canary object, not the backup of all user datasets.
- The current Vercel environment listing showed blank values for `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL`. SMTP password-reset delivery is not configured or verified.
- Vercel SSO protection is configured for preview deployments only; production is intended to be publicly reachable for evaluators. Application authentication and server-side role permissions remain mandatory.
- Vercel SSO protection is enabled for default deployment domains (all except custom domains). Confirm the intended evaluator access path before sharing the default `.vercel.app` URL.

## Production configuration and verification still required

1. Configure an authorised email sender and provider credentials directly in Vercel's encrypted environment manager. For Gmail, use an App Password created after enabling 2-Step Verification; never paste it into chat or source code. Set `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL` consistently, then redeploy and test delivery plus reset completion.
2. Manually run the private Blob recovery verification workflow. It requires `BLOB_READ_WRITE_TOKEN` and `BACKUP_ENCRYPTION_PASSPHRASE` in the protected GitHub environment named `SENTINELAI_DATABASE_URL`. The workflow intentionally uses a disposable synthetic canary and deletes its test objects after successful verification.
3. Test the application upload/finalize/download path with an authenticated analyst and a permitted dataset. Verify owner isolation with a second account and an unauthorised request. The canary workflow does not replace this test.
4. Verify a complete approved-dataset worker run, including persisted metrics, bounded SHAP output, alerts, analyst review and audit history. Worker infrastructure checks alone do not establish this.
5. Complete a deployed security test for CSRF, CORS, rate limits, role escalation, object ownership, IDOR, XSS, upload validation, private-file access, error handling and sensitive-data exposure.
6. Review dependency alerts and rotate credentials if any were ever exposed outside their secret managers.
7. Define and test retention/deletion rules for raw network data and derived model artifacts before accepting sensitive research data.

Never expose Gmail App Passwords, database URLs, Django signing keys or Blob tokens in source code, public issues, screenshots or chat.

## ML safety and interpretation

- A model prediction is not proof that a host or flow is malicious.
- SHAP explains model behaviour, not causality.
- An attack score is not a calibrated probability unless calibration is separately implemented and validated.
- Severity is a triage heuristic, not measured incident impact.
- Held-out benchmark alerts are not live network detections.
- Human analysts remain responsible for investigation outcomes.
- Do not add automated blocking or external network actions to this research MVP.

## Research ethics and data handling

- Use public benchmark datasets or traffic collected with explicit authorisation.
- Obtain institutional approval where required.
- Follow dataset terms and cite the original dataset and paper.
- Do not upload personal, confidential or institutional network data without documented permission.
- Treat uploaded files as untrusted data; never execute them.
- Define retention, access and deletion rules before admitting sensitive research data.
