# SentinelAI Project Status

Last updated: initial repository foundation.

## Completed

- Public GitHub repository established on `main`.
- Project README and research question documented.
- Initial architecture, research plan, security requirements, and test plan documented.
- Dataset provenance and experiment logging guidance added.
- Root ignore rules and environment-variable template added.
- Django REST Framework project scaffold created.
- Public API health endpoint and initial Django test authored.
- React/Vite dashboard shell created with responsive layout and honest empty states.
- CI workflow authored for Django checks/tests and frontend production build.

## Not yet completed or verified

- No dataset has been downloaded, inspected, or approved for the experiment.
- No ML model has been trained; no detection metrics are available.
- No authenticated analyst workflows or database models have been implemented.
- No file-upload or batch-detection endpoint exists yet.
- No SHAP integration exists yet.
- No local or CI test run has been confirmed in this project status.
- No deployment has been configured.

## Next implementation milestones

1. Execute CI and correct any build/test failures.
2. Add dataset schema inspection and safe CSV validation.
3. Implement reproducible data splitting and baseline ML experiments.
4. Add model registry/version metadata and prediction service.
5. Implement database-backed dataset runs, alerts, investigations, and audit trail.
6. Integrate per-event explainability and measured resource benchmarks.
7. Complete independent dataset evaluation and final research reporting.
