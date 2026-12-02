# Security and Privacy Requirements

## Scope

SentinelAI is initially a research prototype for analysing public, labelled network-flow datasets. It is not a production network firewall, and it does not automatically block traffic.

## Data handling

- Use public benchmark datasets or data collected with explicit authorisation.
- Do not upload personal, confidential, or institutional network data without documented permission.
- Validate file type, content, size, encoding, and expected schema.
- Treat uploaded files as untrusted data; never execute them.
- Restrict access to uploaded files and define retention/deletion rules before deployment.
- Avoid committing raw datasets, packet captures, secrets, or private records.

## Application security

Implemented in the current Django foundation:
- Production configuration defaults to DEBUG=False.
- Production startup requires an explicit DJANGO_SECRET_KEY and fails closed if it is missing.
- ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS, and CSRF_TRUSTED_ORIGINS are configurable by environment.
- Session and CSRF cookies are marked secure when DEBUG=False.
- Content-type sniffing is disabled, framing is denied, and a same-origin referrer policy is configured.
- API anonymous and authenticated-user throttling defaults are configured.
- Upload request size is capped through Django's upload settings.
- CI runs Django's deployment security checks with production-like environment settings.

Still required before production:
- Implement real authentication, account lifecycle, and role-based authorization for analyst workflows.
- Add endpoint-specific permissions and audit logging for every sensitive operation.
- Validate uploaded file content and schema at the API boundary; enforce upload count, extension, and retention rules.
- Configure the actual production hostnames, CORS/CSRF origins, HTTPS proxy behaviour, HSTS, and secrets in the hosting platform.
- Use a managed PostgreSQL database, restrict its network access, and test backups and restoration.
- Review dependency vulnerabilities, error handling, logging, rate limits, and operational monitoring.
- Complete security testing against the deployed application.

Development notes:
- The root .env.example is for local development only. Never commit a real .env file or use its placeholder secret in production.
- Enable DJANGO_SECURE_SSL_REDIRECT only after the hosting platform's HTTPS proxy headers are verified.
- Enable HSTS only after HTTPS is stable and all required subdomains are HTTPS-capable.
- Do not store uploaded benchmark files or model artefacts in an ephemeral application filesystem.

## ML safety and interpretation

- A model prediction is not proof that a host or flow is malicious.
- SHAP values explain model behaviour, not causality.
- Present confidence/score carefully and document calibration limitations.
- Keep a human analyst responsible for investigation outcomes.
- Do not introduce automated blocking or external network actions into the MVP.

## Research ethics

Obtain institutional approval where required. Follow dataset terms and applicable privacy/data-protection requirements. Record data provenance and document limitations.
