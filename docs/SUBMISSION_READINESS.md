# SentinelAI submission readiness

**Verification date:** 4 December 2026  
**Default branch:** `main`  
**Merged commit:** `93892c1006960375430e9a0533f4710e16588d35`  
**Merged pull request:** [#3 — Add Vercel + Neon deployment profile](https://github.com/Moana-star/SentinelAI/pull/3)

## Verified engineering checks

| Check | Evidence | Result |
|---|---|---|
| Django backend suite | GitHub Actions run #256, 33 tests | Passed |
| ML pipeline suite | GitHub Actions run #256, 43 tests | Passed |
| React production build | GitHub Actions run #256 | Passed |
| Django system checks | GitHub Actions run #256 | Passed |
| Django production security checks | GitHub Actions run #256 | Passed |
| Migration drift check | GitHub Actions run #256 | Passed |
| Main-branch CI after merge | GitHub Actions run #258 | Passed |
| Neon migrations | Production migration workflow run #6 | Passed |
| Neon schema | 15 public tables present | Verified |
| Production database connectivity | Public `/api/health/` | Passed |
| CSRF endpoint | Public `/api/auth/csrf/` | Passed |
| Session endpoint | `authenticated=false` when signed out | Expected |
| Protected overview/datasets/alerts | HTTP 403 when signed out | Expected access control |
| Public login page | Browser smoke test | Passed |

CI run #256: https://github.com/Moana-star/SentinelAI/actions/runs/47342048164  
Main CI run #258: https://github.com/Moana-star/SentinelAI/actions/runs/47342314992  
Migration run #6: https://github.com/Moana-star/SentinelAI/actions/runs/47335958927

## Production deployment

**Public examiner URL:** https://https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app

The production deployment from the merged `main` commit is READY. The public domain serves the SentinelAI-branded login page without Vercel SSO.

The production API health response is:

```json
{
  "status": "ok",
  "service": "SentinelAI API",
  "database": "connected"
}
```

The CSRF endpoint responds, the session endpoint correctly reports `authenticated=false` when signed out, and protected data endpoints reject anonymous requests with HTTP 403. These results verify routing, database connectivity, and unauthenticated access control; they do not prove a complete authenticated analyst workflow.

The Vercel project root directory and Neon/Django environment configuration have been aligned with the repository-root deployment. The private Blob token remains configured for the primary project.

## Remaining blockers — do not represent these as complete

1. **Initial administrator provisioning:** Neon currently contains zero users and zero SentinelAI role groups. Add `SENTINELAI_ADMIN_USERNAME`, `SENTINELAI_ADMIN_EMAIL`, and `SENTINELAI_ADMIN_PASSWORD` as secrets in the GitHub environment named `SENTINELAI_DATABASE_URL`. Then run **Actions → Bootstrap SentinelAI production administrator** with confirmation `BOOTSTRAP_ADMIN`. Follow `docs/INITIAL_ADMIN_SETUP.md`.
2. **Authenticated end-to-end test:** after provisioning the administrator, verify sign-in, dashboard counts, dataset upload/finalization, research approval, detection queue, worker processing, alert review, investigations, and audit history.
3. **Real benchmark data:** Neon currently contains zero datasets, detection runs, alerts, investigations, and audit events. No CICIDS2017 or UNSW-NB15 CSV was found in the connected conversation/library files.
4. **Research results:** no real-dataset experiment, independent-dataset evaluation, or controlled latency/throughput/memory benchmark has been completed. Do not report detection accuracy, macro-F1, false-positive reduction, or resource-efficiency improvements as achieved.
5. **Dependency security audit:** the Vercel npm install reported four high-severity dependency vulnerabilities. Run a detailed `npm audit`, identify the affected packages, update compatible dependencies and commit a lockfile; do not apply `npm audit fix --force` blindly.
6. **Research protocol review:** the current splitter is row-stratified. Review dataset-specific duplicate, group and timestamp diagnostics before selecting a scientifically appropriate split for each benchmark.

## Research scope and limitations

SentinelAI is an offline, labelled network-flow dataset analysis and analyst decision-support platform. It is not a live packet-capture sensor and does not automatically block traffic. Synthetic fixtures in CI verify software behaviour only; they are not research findings.

**Submission position:** the repository is merged into `main`, CI is green, and the public production login/API deployment is verified. The software deployment milestone is complete. The empirical research submission is not complete until administrator provisioning, authenticated workflow testing, real dataset admission, reproducible CICIDS2017/UNSW-NB15 evaluation, and resource benchmarks are completed.
