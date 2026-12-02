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
- Dataset checks cover missing labels, blank labels, duplicate headers, class distribution, missing feature values, numeric infinite values, and SHA-256 provenance.
- Reproducible two-stage stratified train/validation/test row splitter implemented.
- Splitter validates labels and fractions, records class/row counts and seed, and checks that indices are disjoint and exhaustive.
- Unit tests cover dataset inspection and split validation.
- Django production configuration hardened: DEBUG defaults to false, production requires a real secret key, host/CORS/CSRF settings are environment-configurable, secure cookies and baseline security headers are configured, and API throttling is enabled.
- Local versus production environment setup documented.
- CI now includes Django deployment security checks using production-like settings.

## Verified in GitHub Actions

- Latest fully verified run before the security-hardening commits: all three jobs passed — Django API tests, React production build, and ML data validation tests.
- Run: https://github.com/Moana-star/SentinelAI/actions/runs/46894522793
- The new security-hardening and production-check workflow run is pending; do not treat it as passed until its jobs complete.

## Not yet completed or verified

- No benchmark dataset has been downloaded, inspected, or approved for the actual research experiment.
- No ML model has been trained; no detection metrics are available.
- The current splitter is row-stratified; duplicate-flow, capture-group, and time-based leakage checks remain dataset-specific work.
- No authenticated analyst workflows or database models have been implemented.
- No file-upload or batch-detection endpoint exists yet.
- No SHAP integration exists yet.
- No measured inference or memory benchmark has been produced.
- No deployment has been configured.

## Next implementation milestones

1. Confirm the production security check and full CI workflow are green.
2. Inspect the exact CICIDS2017 labelled CSV file(s) selected for the research.
3. Review duplicate/overlap risks and document label handling for the selected dataset.
4. Build leakage-aware preprocessing and baseline ML experiments with validation-only model selection.
5. Add false-alert analysis and resource benchmarks.
6. Implement database-backed dataset runs, alerts, investigations, and audit trail.
7. Integrate per-event explainability and independent dataset evaluation.
8. Complete the final research report, security review, accessibility review, and technical defence.
9. Configure and deploy the verified application to Vercel, then run production smoke and security tests.
