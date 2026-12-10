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

## Verified CI execution — 4 December 2026

GitHub Actions run #256 passed on the merge-updated branch, and run #258 passed on the merged `main` commit:

| Suite/check | Result |
|---|---:|
| Django backend tests | 33 passed |
| ML pipeline tests | 43 passed |
| React production build | Passed |
| Django system checks | Passed |
| Django production security checks | Passed |
| Migration drift check | Passed |

- Run #256: https://github.com/Moana-star/SentinelAI/actions/runs/47342048164
- Main run #258: https://github.com/Moana-star/SentinelAI/actions/runs/47342314992
- Production Neon migration run #6: https://github.com/Moana-star/SentinelAI/actions/runs/47335958927

## Live production smoke checks

Public production URL: https://https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app

- Public login page loads without Vercel SSO or an application error.
- `GET /api/health/` returns `status=ok` and `database=connected`.
- `GET /api/auth/csrf/` returns a CSRF token.
- `GET /api/auth/session/` returns `authenticated=false` when signed out.
- Unauthenticated `GET /api/overview/`, `/api/datasets/`, and `/api/alerts/` return HTTP 403, as expected for protected endpoints.

These checks establish public page availability, API routing, database connectivity, CSRF setup, and anonymous access control. They do not establish a successful authenticated session or a complete analyst workflow.

## Still pending

- Provision the initial administrator and SentinelAI role groups using `.github/workflows/bootstrap-production-admin.yml`.
- Sign in and test the authenticated dashboard, dataset upload/finalization, research approval, detection queue, worker processing, alert review, investigations, and audit history.
- Run a real CICIDS2017 dataset after provenance, feature semantics, label mapping, and leakage review.
- Run the independent UNSW-NB15 evaluation.
- Measure latency, throughput, peak memory, and artifact size on documented hardware.
- Review and remediate the four high-severity npm dependency audit findings reported during the Vercel build.

No real benchmark dataset has been registered in Neon as of this verification. The production tables currently contain zero users, role groups, datasets, detection runs, alerts, investigations, and audit events. Synthetic CI fixtures are software tests only and must not be presented as research findings.

Tests are reported as passed only when an actual CI run or documented local execution confirms them. See `docs/SUBMISSION_READINESS.md` for the complete deployment and submission boundary.
