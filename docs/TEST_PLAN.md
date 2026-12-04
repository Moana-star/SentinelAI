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

## Verified test execution — 4 December 2026

The full GitHub Actions run 251 completed successfully on commit `df08bc11cf4c0ba4651784f3791fc001b4e535f8`:

| Suite/check | Result |
|---|---:|
| Django backend tests | 33 passed |
| ML pipeline tests | 43 passed |
| React production build | Passed |
| Django system checks | Passed |
| Django production security checks | Passed |
| Migration drift check | Passed |

Run: https://github.com/Moana-star/SentinelAI/actions/runs/47329732246

A separate production database migration workflow also completed successfully: https://github.com/Moana-star/SentinelAI/actions/runs/47335958927.

## Live smoke checks

- Public login page at https://sentinelai-platform-preview.vercel.app loads without Vercel SSO or an application error.
- `GET /api/health/` returned `status=ok` and `database=connected`.
- `GET /api/auth/csrf/` returned a CSRF token and cookie.
- Unauthenticated `GET /api/overview/` returned HTTP 403, as expected for a protected endpoint.

These checks establish public page availability, API routing, and database connectivity. They do not establish a successful authenticated session or a complete analyst workflow.

## Still pending

- Provision the initial administrator and SentinelAI role groups using the guarded workflow in `.github/workflows/bootstrap-production-admin.yml`.
- Sign in and test the authenticated dashboard, dataset upload/finalization, research approval, detection queue, worker processing, alert review, investigations, and audit history.
- Run a real CICIDS2017 dataset after provenance, feature semantics, label mapping, and leakage review.
- Run the independent UNSW-NB15 evaluation.
- Measure latency, throughput, peak memory, and artifact size on documented hardware.

No real benchmark dataset has been registered in Neon as of this verification. The production tables currently contain zero users, role groups, datasets, detection runs, alerts, investigations, and audit events. Synthetic CI fixtures are software tests only and must not be presented as research findings.

Tests are reported as passed only when an actual CI run or documented local execution confirms them. See `docs/SUBMISSION_READINESS.md` for the complete deployment and submission boundary.
