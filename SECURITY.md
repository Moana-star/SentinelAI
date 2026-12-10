# Security policy

SentinelAI handles authentication, research datasets, network-flow metadata, private object storage, and model artifacts. Please treat security reports and production data carefully.

## Supported version

Security fixes are applied to the current default branch, `main`. Older commits and deployments may not contain the latest fixes.

## Reporting a vulnerability

Please do not publish exploitable details, credentials, personal information, private network records, or proof-of-concept data in a public issue.

Use the repository owner's private GitHub contact route to request a coordinated disclosure channel. Include:

- A concise description and potential impact.
- Affected component, endpoint, or commit, if known.
- Reproduction steps using a safe test environment.
- Any suggested mitigation.

Do not access, modify, download, or retain another person's data while validating a suspected issue. Stop testing if you encounter real user data or production secrets.

## Sensitive information

Never commit or post:

- Django secret keys, database URLs, SMTP or payment credentials.
- Vercel Blob tokens or registered sensor bearer tokens.
- Private datasets, evidence attachments, or model artifacts.
- Personal information or confidential network telemetry.

If a credential may have been exposed, revoke or rotate it immediately in the provider's secret manager and assess whether related data was accessed.

## Security scope

The security controls documented in [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) describe implementation and test coverage, not an independent penetration-test certification. SentinelAI is not a firewall or automated blocking system. Registered sensor telemetry ingestion is not equivalent to validated live threat detection.
