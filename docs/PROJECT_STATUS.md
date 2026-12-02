# SentinelAI Project Status

Last updated: 2 December 2026.

## Completed

- Public GitHub repository established on `main`.
- Project README and research question documented.
- Initial architecture, research plan, security requirements, and test plan documented.
- Dataset provenance and experiment logging guidance added.
- Root ignore rules and environment-variable template added.
- Django REST Framework project scaffold created.
- Public API health endpoint and initial Django test authored.
- React/Vite dashboard shell created with responsive layout and honest empty states.
- CI workflow covers Django checks/tests, React production build, and ML data validation tests.
- Chunked CSV dataset inspector implemented.
- Dataset checks cover missing labels, blank labels, duplicate headers, class distribution, missing feature values, and numeric infinite values.
- Unit tests added for dataset inspection and validation.

## Verified in GitHub Actions

- Django system checks passed.
- Django backend tests passed.
- React production build passed.
- ML validation job has been added; its latest run is still being checked.

## Not yet completed or verified

- No benchmark dataset has been downloaded, inspected, or approved for the actual research experiment.
- No ML model has been trained; no detection metrics are available.
- No authenticated analyst workflows or database models have been implemented.
- No file-upload or batch-detection endpoint exists yet.
- No SHAP integration exists yet.
- No measured inference or memory benchmark has been produced.
- No deployment has been configured.

## Next implementation milestones

1. Confirm the complete CI run, including ML unit tests.
2. Inspect the exact CICIDS2017 CSV file(s) selected for the research.
3. Implement documented label handling and leakage-aware train/validation/test splitting.
4. Build baseline ML experiments and validation-only model selection.
5. Add false-alert analysis and resource benchmarks.
6. Implement database-backed dataset runs, alerts, investigations, and audit trail.
7. Integrate per-event explainability and independent dataset evaluation.
8. Complete the final research report and technical defence.
