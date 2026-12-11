# SentinelAI Vercel deployment and acceptance runbook

**Scope:** the Vercel-hosted SentinelAI application and API, isolated preview project, and external services required for acceptance. This document does not authorise production deployment, data deletion, or subscription activation.

## 1. Vercel projects and release boundary

- Production application project: `sentinelai`.
- Isolated test project: `sentinelai-platform-preview`.
- Work on `feat/professional-research-platform` and deploy only to Preview.
- Keep the preview project's SSO protection enabled while testing.
- Do not promote a preview deployment to Production until CI, browser acceptance and the independent review are complete.
- **Last confirmed READY feature-branch preview (11 December 2026):** commit `10f66183c458e96003a0ea73b41b06cb97261f5f`, deployment `dpl_3M3aPnF6aeWsjJ3eML9kyP8J2Der`, URL https://sentinelai-platform-preview-mj62d2sfe-naom6083-2980.vercel.app. Preview SSO remains enabled.
- The last confirmed READY documentation preview is commit `774ba835e5b7ea192ca0c487df0dcb3ccd038903`, deployment `dpl_HraqyKZiWpnEuCCHZemk6zCPe4ck`, URL https://sentinelai-platform-preview-5n2xug1za-naom6083-2980.vercel.app. Later documentation-only commits are not yet confirmed deployed; verify READY for the latest branch SHA before treating the current documentation as deployed. A successful build does not prove external integrations or authenticated workflow acceptance.
- **Current public production:** Vercel reports READY for `main` commit `a0db69a028bc677b3955d60970d94f6564683722`, URL https://sentinelai-naom6083-2980.vercel.app. PR #9 is still unmerged and must not be represented as deployed to production.
- PR #9 is substantially diverged from `main`, and GitHub reports it is not mergeable. Reconcile and review the branch history before any merge or production promotion. Confirm each deployment's commit SHA; a READY deployment for an older SHA is not sufficient.

The preview project's non-secret Gmail transport configuration is set to `smtp.gmail.com:587` with STARTTLS, and its `FRONTEND_BASE_URL` points to the preview domain. Actual mail delivery is not configured until the owner supplies a sender address and Gmail App Password.

## 2. Preview environment variables

Set values in Vercel Project → Settings → Environment Variables, targeting **Preview only** unless the release owner explicitly approves another target.

| Variable | Purpose | Current state |
|---|---|---|
| `DATABASE_URL` | Neon PostgreSQL pooled URL | Present in preview project |
| `DJANGO_SECRET_KEY` | Django signing secret | Present |
| `DJANGO_DEBUG` | Must be false | Present |
| `DJANGO_ALLOWED_HOSTS` | Allowed preview hostnames | Present |
| `BLOB_READ_WRITE_TOKEN` | Existing Blob SDK credential | Present across the preview project's production, preview and development targets; do not overwrite or assume it belongs to the dedicated evidence store |
| `FRONTEND_BASE_URL` | Links in verification, reset and invitation emails | Set to preview domain |
| `EMAIL_HOST` | Gmail SMTP host | Set to `smtp.gmail.com` |
| `EMAIL_PORT` | SMTP submission port | Set to `587` |
| `EMAIL_USE_TLS` | STARTTLS | Set to true |
| `EMAIL_USE_SSL` | Implicit SSL | Set to false |
| `EMAIL_HOST_USER` | Owner-controlled Gmail sender | Awaiting owner value |
| `EMAIL_HOST_PASSWORD` | Gmail App Password | Awaiting owner secret |
| `DEFAULT_FROM_EMAIL` | Sender identity controlled by that Gmail account | Awaiting owner value |
| `REQUIRE_EMAIL_VERIFICATION` | Require email verification before sign-in | Enable only after SMTP is tested |
| `EVIDENCE_SCANNER_URL` | HTTPS scanner gateway base URL | Awaiting gateway deployment |
| `EVIDENCE_SCANNER_TOKEN` | Bearer token for scanner gateway | Awaiting generated secret |
| `EVIDENCE_CLAMAV_TIMEOUT_SECONDS` | Scanner request timeout | Defaults to 8 |
| `VIRUSTOTAL_API_KEY` | VirusTotal enrichment | Awaiting API credential |
| `DARAJA_ENVIRONMENT` | Payment environment | Set to `sandbox` for testing |
| `DARAJA_CONSUMER_KEY` | Daraja sandbox consumer key | Awaiting credential |
| `DARAJA_CONSUMER_SECRET` | Daraja sandbox consumer secret | Awaiting credential |
| `DARAJA_SHORTCODE` | Daraja test shortcode | Use the sandbox app's assigned value |
| `DARAJA_PASSKEY` | Daraja sandbox passkey | Awaiting credential |
| `DARAJA_CALLBACK_URL` | Public HTTPS callback route | Must be the deployed preview callback URL |
| `DARAJA_CALLBACK_TOKEN` | Random callback verification token | Awaiting generated secret |

Never put API keys, passwords, passkeys, bearer tokens or database URLs in source control, issue comments, screenshots or chat messages. Enter them directly into Vercel's encrypted environment-variable UI.

## 3. Private evidence Blob-store connection

A dedicated private Blob store named `sentinelai-preview-private-evidence` exists in region `bom1`, but it is currently **unconnected and empty**. The preview project also has an existing `BLOB_READ_WRITE_TOKEN` variable across multiple targets. Its association with the dedicated evidence store has not been verified. Do not replace it, broaden its scope, or use it for retention/purge acceptance.

The Vercel CLI can preview an existing-store connection without applying it. From a terminal with the Vercel CLI authenticated to the correct team, run:

```bash
vercel storage connect store_rlt5OLTiCqrNWpby --project sentinelai-platform-preview --environment preview --dry-run --json
```

Review the proposed environment-variable changes before applying anything. **Stop if the preview shows that it will create, replace, or change the scope of the existing `BLOB_READ_WRITE_TOKEN`.** The current Django storage adapter uses the Python `vercel-blob` SDK and expects its configured credential; a connection using a different OIDC or prefixed-token scheme must not be assumed compatible until that adapter is explicitly configured and tested. Do not run the command again without `--dry-run` until the credential mapping is confirmed.

After a safe preview-only connection is established, verify an upload, authorized download, cross-user denial, and retention dry-run using non-sensitive test files. Do not run a destructive purge acceptance against real evidence.

## 4. Malware scanning architecture

Vercel Functions host the Django API, but they do not provide a persistent daemon suitable for running ClamAV and maintaining its virus database. SentinelAI therefore supports a small authenticated HTTPS scanner gateway that connects to ClamAV over a private container network.

The repository contains:
- `scanner_gateway/app.py` — bearer-authenticated scan endpoint.
- `scanner_gateway/Dockerfile` and `requirements.txt` — gateway container.
- `docker-compose.scanner.yml` — local gateway + ClamAV stack.
- `backend/api/evidence_scanning.py` — Vercel backend client.
- `backend/api/management/commands/verify_evidence_scanner.py` — benign and EICAR acceptance test.

Deploy the gateway and ClamAV as a private container service. Publish only the gateway over HTTPS, protect it with a strong random bearer token, restrict ingress where supported, and never publish ClamAV TCP port 3310. Configure `EVIDENCE_SCANNER_URL` and `EVIDENCE_SCANNER_TOKEN` in the Vercel Preview environment.

Run the local stack using the instructions in `scanner_gateway/README.md`. After the Vercel preview is redeployed, run:

```bash
cd backend
python manage.py verify_evidence_scanner
```

Acceptance requires:
- Benign test payload returns `clean`.
- EICAR test signature returns `infected`.
- Missing token, unreachable gateway, malformed response and timeout never return `clean`.
- No test sample is persisted as case evidence.
- The raw ClamAV port is not publicly reachable.

Until this test passes, evidence remains quarantined and must not be treated as safe.

## 4. Evidence retention and purge acceptance

Do not use production evidence for purge testing.

1. Connect a separate private Vercel Blob store to the isolated preview project, replacing the inherited Blob token only in Preview.
2. Verify the preview backend can write and read a test object from that store.
3. Create synthetic evidence records in the preview database and set short test retention dates.
4. Run `python manage.py purge_expired_evidence --limit 100` without `--execute`.
5. Confirm legal-held evidence is excluded and audit metadata is retained.
6. Run `--execute` only after a reviewer approves the non-production test and confirms the preview store/database.
7. Record the test output and cleanup evidence.

An institution-approved retention schedule is required before applying real retention rules to institutional data.

## 5. Email and account-security acceptance

After configuring the sender address and App Password in Vercel Preview:
1. Send a verification email to a controlled test mailbox.
2. Verify the account using the single-use, time-limited link.
3. Confirm an unverified account cannot sign in when `REQUIRE_EMAIL_VERIFICATION=true`.
4. Test resend verification and generic responses for unknown email addresses.
5. Test password reset, expiry and token reuse.
6. Confirm login throttling, failed-login audit records, new-network notifications and session revocation.
7. Do not enable email verification until delivery and recovery have passed.

## 6. Workspace invitation acceptance

Use two controlled accounts with different email addresses:
1. Account A creates a preview workspace.
2. Account A invites Account B by email with the least privilege required.
3. Account B signs in using the invited email and accepts the invitation.
4. Confirm the invitation is single-use and expires after seven days.
5. Confirm Account C cannot accept Account B's invitation.
6. Confirm Account A can revoke a pending invitation.
7. Confirm Account B can access only its new workspace and permitted records.
8. Confirm all membership changes are recorded in the audit trail.

## 7. VirusTotal and M-Pesa

### VirusTotal
Configure `VIRUSTOTAL_API_KEY` in Preview. Test valid public indicators, invalid inputs, not-found responses, provider rate limits and timeouts. Do not upload private evidence files to the provider.

### Daraja sandbox
Configure all `DARAJA_*` values in Preview. Verify STK Push, callback token, STK Query confirmation, receipt persistence, duplicate callback handling, cancellation, failure and subscription expiry. A subscription must never be activated from a browser success state alone.

## 8. Two-account isolation and release evidence

After the current feature branch receives a READY Vercel Preview deployment:
- Use two independent accounts.
- Test workspace, project, dataset, case, evidence, notification and audit visibility.
- Confirm viewer permissions cannot mutate records.
- Confirm the account owner can revoke sessions.
- Confirm paid operations are denied without an active entitlement.
- Save screenshots and sanitized logs without secrets or personal data.

The final release requires successful CI on the exact branch head, a READY preview deployment of that head, all applicable acceptance tests, institution-approved retention terms, and an independent security review. Production deployment is a separate approval step.
