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

- Use Django's password hashing and secure session/authentication controls.
- Enforce authorization on every protected API endpoint.
- Validate all input on the server.
- Apply upload limits and rate limiting.
- Use environment variables for secrets and database credentials.
- Configure production DEBUG=False, HTTPS, secure cookies, allowed hosts, and restrictive CORS.
- Avoid returning stack traces, secrets, or sensitive data in API errors.
- Restrict database network access and maintain backups.
- Log important security events without logging credentials or unnecessary sensitive payloads.

## ML safety and interpretation

- A model prediction is not proof that a host or flow is malicious.
- SHAP values explain model behaviour, not causality.
- Present confidence/score carefully and document calibration limitations.
- Keep a human analyst responsible for investigation outcomes.
- Do not introduce automated blocking or external network actions into the MVP.

## Research ethics

Obtain institutional approval where required. Follow dataset terms and applicable privacy/data-protection requirements. Record data provenance and document limitations.
