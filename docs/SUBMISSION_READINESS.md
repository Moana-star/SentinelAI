# SentinelAI submission readiness

**Verification date:** 4 December 2026  
**Default branch:** `main`  
**Current source commit:** `76478cd1bca860b2744449261dc0cb193a10924e`  
**Merged platform PR:** [#3](https://github.com/Moana-star/SentinelAI/pull/3)  
**Merged dependency-security PR:** [#4](https://github.com/Moana-star/SentinelAI/pull/4)

## Verified engineering and security checks

| Check | Evidence | Result |
|---|---|---|
| Django backend suite | Main CI run #275 | Passed |
| ML pipeline suite | Main CI run #275 | Passed |
| React production build | Main CI run #275 | Passed |
| Django system checks | Main CI run #275 | Passed |
| Django production security checks | Main CI run #275 | Passed |
| Migration drift check | Main CI run #275 | Passed |
| Production Neon migrations | Migration workflow run #6 | Passed |
| Neon schema | 15 public tables | Verified |
| Frontend dependency audit | Audit workflow run #13 | 0 vulnerabilities |
| Vercel Blob SDK compatibility | `handleUpload` import check | Passed |
| Reproducible frontend install | `npm ci` from committed lockfile | Passed |
| Frontend production build with locked dependencies | Audit workflow run #13 | Passed |

Main CI run #275: https://github.com/Moana-star/SentinelAI/actions/runs/47345133301  
Dependency audit run #13: https://github.com/Moana-star/SentinelAI/actions/runs/47345133310  
Production migration run #6: https://github.com/Moana-star/SentinelAI/actions/runs/47335958927

The frontend security audit initially found four high-severity findings in the `@vercel/blob` dependency tree. PR #4 pinned the SDK to the audited compatible `2.4.0` release. The follow-up audit reports zero high, critical, moderate, or low vulnerabilities. The client `handleUpload` export is explicitly tested, and the frontend build passes. A reproducible `frontend/package-lock.json` is committed on `main`.

## Production deployment

**Public examiner URL:** https://https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app

The latest production deployment from `main` is READY and serves the primary domain. The API health endpoint returns `status=ok` and `database=connected`. The CSRF endpoint responds, the session endpoint returns `authenticated=false` when signed out, and the dataset-upload endpoint exists and rejects GET with HTTP 405 because it accepts POST only.

These checks verify deployment, routing, database connectivity, CSRF initialization, and the expected unauthenticated state. They do not prove a successful authenticated analyst workflow or a successful private upload.

## Production database state — 4 December 2026

A direct Neon query confirmed:

| Record type | Current count |
|---|---:|
| Django users | 0 |
| Role groups | 0 |
| Registered datasets | 0 |
| Detection runs | 0 |
| Alerts | 0 |
| Investigations | 0 |
| Audit events | 0 |

## Remaining blockers — do not represent these as complete

1. **Initial administrator provisioning:** add `SENTINELAI_ADMIN_USERNAME`, `SENTINELAI_ADMIN_EMAIL`, and `SENTINELAI_ADMIN_PASSWORD` as secrets in GitHub environment `SENTINELAI_DATABASE_URL`. Use a unique password of at least 14 characters. Then run **Actions → Bootstrap SentinelAI production administrator** with confirmation `BOOTSTRAP_ADMIN`. Follow `docs/INITIAL_ADMIN_SETUP.md`. Do not share the password in chat or commit it to the repository.
2. **Authenticated end-to-end test:** after provisioning, verify sign-in, dashboard, role permissions, dataset upload/finalization, research approval, worker processing, alerts, investigations, private downloads, and audit history.
3. **Real benchmark data:** no CICIDS2017 or UNSW-NB15 benchmark CSV has been registered or supplied in the connected files. Obtain the documented labelled CSVs, preserve originals, and record provenance, licence/terms, versions and SHA-256 checksums.
4. **Dataset-specific split/leakage review:** the current experiment runner uses a stratified random row split. Group and timestamp options currently provide diagnostics, not group-aware or temporal splitting. Review duplicates, capture/session overlap, timestamps and label proxies before interpreting any metrics. Do not claim leakage-free evaluation solely from a clean diagnostic.
5. **Research results:** no real-dataset experiment, independent-dataset evaluation, or controlled latency/throughput/memory benchmark has been completed. Do not report accuracy, macro-F1, false-positive reduction, or resource-efficiency improvements as achieved.

## Research scope and limitations

SentinelAI is an offline, labelled network-flow dataset analysis and analyst decision-support platform. It is not a live packet-capture sensor and does not automatically block traffic. Synthetic fixtures in CI verify software behaviour only; they are not research findings.

**Submission position:** repository integration, database migrations, public production deployment, main CI, dependency remediation and lockfile verification are complete. The remaining work is initial access provisioning, authenticated workflow testing, benchmark data admission, leakage-aware evaluation and measured research results. The software is demonstrable as a deployed research prototype; the empirical research submission is not yet complete.
