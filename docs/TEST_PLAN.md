# SentinelAI Test Plan

## Backend tests

- Health endpoint returns a stable JSON response.
- Authentication and role permissions are enforced for protected endpoints.
- Invalid, oversized, malformed, and unsupported uploads are rejected safely.
- Dataset schema validation reports actionable errors.
- Detection jobs retain model and dataset version metadata.
- Alert status changes and investigation notes are permission-checked and audited.
- API errors do not expose stack traces or secrets.

## Frontend tests

- Dashboard loads without fabricated operational metrics.
- API unavailable state is visible and understandable.
- Navigation and responsive layouts work on mobile and desktop.
- Upload validation errors are readable.
- Alert and explanation views distinguish model output from analyst conclusions.

## ML pipeline tests

- Preprocessing handles missing, malformed, and unexpected values deterministically.
- Train/validation/test splits do not overlap unexpectedly.
- Learned preprocessing is fitted on training data only.
- Resampling is applied only to training data.
- Threshold selection does not inspect the final test set.
- Metrics are computed correctly on known toy examples.
- Model save/load produces consistent predictions.
- Explanations correspond to the same model version and feature ordering as predictions.

## Performance tests

Measure inference latency, throughput, and memory on documented hardware. Separate model inference time from data loading, preprocessing, and explanation time. Use representative batch sizes and repeat measurements.

## Research validity

- Report class-wise results and confusion matrices.
- Include false-positive rate and false alerts per 10,000 benign records.
- Document dataset provenance, sampling, label mapping, and split design.
- Keep independent-dataset evaluation separate from model selection.
- Record failed runs and deviations from the planned protocol.

## Verified main-branch CI — 4 December 2026

Main CI run #275 passed:

| Suite/check | Result |
|---|---:|
| Django backend tests | Passed |
| ML data validation tests | Passed |
| React production build | Passed |
| Django system checks | Passed |
| Django production security checks | Passed |
| Migration drift check | Passed |

Run: https://github.com/Moana-star/SentinelAI/actions/runs/47345133301

## Verified frontend dependency security checks

Audit workflow run #13 passed all steps:

- Generated the frontend lockfile.
- Installed dependencies with `npm ci`.
- `npm audit` reported 0 vulnerabilities.
- Verified the `@vercel/blob/client` `handleUpload` export.
- Built the frontend successfully.
- Committed `frontend/package-lock.json` to `main`.

Run: https://github.com/Moana-star/SentinelAI/actions/runs/47345133310  
Security remediation: https://github.com/Moana-star/SentinelAI/pull/4

## Live production smoke checks

Public production URL: https://https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app

- Public login page loads without Vercel SSO or an application error.
- `GET /api/health/` returns `status=ok` and `database=connected`.
- `GET /api/auth/csrf/` returns a CSRF token.
- `GET /api/auth/session/` returns `authenticated=false` when signed out.
- Unauthenticated `GET /api/overview/`, `/api/datasets/`, and `/api/alerts/` return HTTP 403.
- `GET /api/dataset-upload/` returns HTTP 405, confirming the route is present and POST-only.

These checks establish public page availability, API routing, database connectivity, CSRF setup, and anonymous access control. They do not establish a successful authenticated session or a complete analyst workflow.

## Still pending

- Add the three administrator secrets to GitHub environment `SENTINELAI_DATABASE_URL` and run the guarded administrator bootstrap workflow.
- Sign in and test the authenticated dashboard, role permissions, dataset upload/finalization, research approval, detection queue, worker processing, private download, alert review, investigations, and audit history.
- Obtain and admit real CICIDS2017 and UNSW-NB15 labelled CSV data.
- Review feature semantics, label mapping, duplicates, capture/session overlap, timestamps and possible target proxies. The current runner's group/timestamp options are diagnostics only; they do not create group-aware or time-aware splits.
- Run reproducible real-dataset experiments and report confusion matrices, class-wise metrics, FPR, macro-F1, and independently evaluated results.
- Measure latency, throughput, peak memory, and artifact size on documented hardware.

Neon currently contains zero users, role groups, datasets, detection runs, alerts, investigations, and audit events. No real benchmark data has been registered. Synthetic CI fixtures are software tests only and must not be presented as research findings.

See `docs/SUBMISSION_READINESS.md` and `docs/RESEARCH_PROTOCOL.md` for the submission boundary and research method.
