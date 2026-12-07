# SentinelAI submission readiness

**Verification date:** 7 December 2026  
**Repository:** `Moana-star/SentinelAI`  
**Production branch:** `main`  
**Research-platform code merge:** PR #8, squash commit `f2ec3309bb89f1a3f926e3e89c95e45fa86a1591`  
**Research protocol update commit:** `75248e65497cb4d226aa72b61906d6daaf9b6ad6`

## 1. Release and Vercel state

- Vercel project: `sentinelai`, linked to `Moana-star/SentinelAI`.
- Primary production URL: https://sentinelai-ruddy-pi.vercel.app
- Existing production deployment remains READY, but still serves the earlier main commit `f85942bd970566f9af99e8e4722b5413ab638077`.
- The research-platform preview for code commit `2338ad1f695302113add7c85fc541f1224592c54` built successfully and is READY at https://sentinelai-1df93g178-naom6083-2980.vercel.app.
- Preview access is protected by the team's Vercel SSO policy; unauthenticated page retrieval returns login_required.
- The Vercel Hobby team reached its deployment API daily limit (more than 100 deployments). Vercel rejected the production deployment request with HTTP 402 and a 24-hour retry window. The GitHub Vercel checks on the merge commit also report `build-rate-limit`.
- The production alias `sentinelai-ruddy-pi.vercel.app` still maps to the earlier READY deployment. The new research-platform code has **not** yet been promoted to the public production alias.
- Do not change alias routing to force a preview deployment into production. Retry a proper production deployment through Vercel after the quota resets, or resolve the plan limit in Vercel.

No Railway service is configured or required by this release procedure.

## 2. Automated code validation

The latest completed pull-request checks for code commit `2338ad1f695302113add7c85fc541f1224592c54` passed:

- Django API tests, Django system checks, production security checks and migrations.
- ML data-validation and explainability tests.
- React production build.
- CICIDS2017 acquisition, checksum verification, inspection and experiment workflow (#43).
- UNSW-NB15 acquisition, checksum verification, official test-partition inspection and experiment workflow (#12).

The benchmark workflows produced downloadable GitHub Actions artifacts. Artifact retention is temporary; download and archive the run records before expiry if long-term research retention is required.

## 3. Research benchmark evidence

### CICIDS2017 Friday afternoon DDoS subset

- 225,745 rows; 97,718 BENIGN and 128,027 DDoS.
- Pinned mirror revision and SHA-256 recorded in the [latest rerun report](../research/results/CICIDS2017-Friday-DDoS-20261207-rerun.md).
- XGBoost selected using validation macro-F1; identical feature-fingerprint groups were kept within one split.
- At the validation-selected threshold, held-out attack precision/recall/F1 were approximately 99.995%, with 1 false alert among 14,757 benign records (0.0068% FPR).
- The standard held-out summary reported macro-F1 0.999880.
- This is one DDoS scenario, not the complete CICIDS2017 dataset. Capture/session/time independence has not been established, repeated feature patterns remain flagged for review, and the near-perfect result must not be generalized.

### UNSW-NB15 official partitions

- 175,341 training rows and 82,332 official test rows.
- Pinned mirror revision, SHA-256 values and licence caveats are recorded in the [UNSW-NB15 report](../research/results/UNSW-NB15-20261207.md).
- Excluded `id` and `attack_cat` from model features; removed 10,279 exact feature overlaps from the training side; preserved the official test partition.
- XGBoost selected using validation macro-F1.
- On the official test partition, macro-F1 was 0.86926. At the validation-selected alert threshold, attack precision was 96.12%, attack recall 90.40%, and benign FPR 4.473% (1,655 of 37,000 benign rows).
- The 1% benign FPR cap selected on validation did **not** transfer to the official test partition. This is an important research finding, not a result to conceal.
- Feature-fingerprint grouping is not a capture-, host-, session- or temporal-independence audit; conflicting-label groups remain flagged.

Both benchmark runs are exploratory CI experiments, not independent replication, not production dataset registrations, and not proof of live-network detection.

## 4. Merged platform capabilities

PR #8 added or expanded:

- Owner-scoped workspace records and read-only Research Evaluator permissions.
- Administrator-only dataset approval/rejection with structural validation and human review notes.
- Dataset intelligence and duplicate-header-safe CSV inspection.
- Threat analytics and model comparison.
- Model metrics including ROC-AUC/PR-AUC where valid, per-class scores, confusion matrices and measured throughput.
- Bounded SHAP explanations and optional XGBoost integration.
- CSV exports, browser print-to-PDF reports, notifications/activity and system-health views.
- Administrator user/group links and audit-oriented workflows.

The dark SentinelAI research identity was retained. The new Vercel preview build completed; a human visual check of the SSO-protected preview and a public production smoke test are still required after the proper production release.

## 5. Remaining release blockers

1. **Vercel production release:** wait for the Hobby deployment quota reset or resolve the Vercel plan limit, then create a proper production deployment from the latest `main` commit. Verify the production alias points to that deployment.
2. **Gmail password recovery:** Gmail SMTP host/port/TLS settings are present, but `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `DEFAULT_FROM_EMAIL` are blank in Vercel. Add the Gmail address and a Google App Password directly in Vercel's encrypted environment variables. Never send the App Password in chat. Then test a real reset email and single-use expiring link.
3. **Administrator privileges:** the workspace screenshot showed the signed-in account as Research Evaluator. That role is read-only. An authorised administrator must grant analyst/admin privileges before dataset approval and administrative actions can be demonstrated.
4. **Authenticated end-to-end workflow:** after production release, test registration, login, reset, dataset upload/finalization, inspection, admin approval, experiment queueing, worker execution, SHAP, alert review, investigations, exports and audit events.
5. **Scheduled worker:** `.github/workflows/sentinelai-worker.yml` now provides a bounded GitHub Actions runner every 15 minutes; Vercel still hosts the frontend and Django API, and Railway is not used. The runner requires `SENTINELAI_DATABASE_URL`, `DJANGO_SECRET_KEY` and `BLOB_READ_WRITE_TOKEN` in the GitHub environment named `SENTINELAI_DATABASE_URL`. The workflow currently skips safely when any secret is missing. Add the Blob token directly in GitHub (never in chat), manually dispatch one run, and verify Neon/Blob access, validation, processing, retries and stored outputs before calling the worker operational. This is scheduled execution, not a persistent daemon; live heartbeat and stale-run recovery still need verification.
6. **Private storage:** Vercel Blob configuration is present, but verify upload/download authorization, user isolation, retention and worker access with a production round-trip test.
7. **Database backups:** a manual Neon snapshot `sentinelai-production-pre-release-2026-12-07` was created and retained until 6 January 2027. It was restored into a separate verification branch; the branch reached READY and its 23 migration rows, 0 dataset records and 1 user record matched production. The verification branch expires on 14 December 2026. Neon automatic snapshot scheduling and protected branches are unavailable on the current plan. A weekly encrypted PostgreSQL backup workflow is now in the repository; it requires `SENTINELAI_DATABASE_URL` and `BACKUP_ENCRYPTION_PASSPHRASE` in the GitHub environment, then needs a successful scheduled backup run. See [backup and restore procedure](BACKUP_AND_RESTORE.md). The PostgreSQL dump does not back up Vercel Blob objects; object backup/restore remains outstanding.
8. **Independent research review:** inspect duplicate/conflicting-label groups, capture/session/time effects, feature semantics and the UNSW threshold transfer failure. Repeat experiments where appropriate before publication.
9. **Controlled performance study:** repeat latency and memory tests on documented, comparable hardware before claiming resource efficiency.
10. **License decision:** the repository has no open-source license. Add one only after the project owner chooses the intended reuse terms.

## 6. Scope and honest product description

SentinelAI is an explainable, offline, labelled network-flow intrusion-detection research and analyst decision-support platform. It supports dataset inspection, reproducible experiments, model evaluation, bounded SHAP explanations, alert/investigation workflows and audit-oriented review.

It is not a live packet-capture sensor, a real-time SOC monitoring service, an automated firewall, or an automatic traffic-blocking system. Predictions are investigation signals, not proof of malicious activity.

**Current position:** expanded research-platform code merged; CI and both benchmark acquisition/experiment workflows passed; Vercel preview is READY; public production remains on the earlier commit because the Vercel Hobby deployment quota was reached. Gmail delivery, administrator access, production end-to-end workflows, persistent worker operation, private-storage round-trip, backups and independent research audit remain outstanding.
