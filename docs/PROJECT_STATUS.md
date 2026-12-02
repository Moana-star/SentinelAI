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
- Chunked CSV dataset inspector implemented, including class counts, missing values, numeric infinities and SHA-256 provenance.
- Reproducible two-stage stratified train/validation/test row splitter implemented, with label/fraction checks and disjoint/exhaustive index validation.
- Baseline ML experiment pipeline implemented for Logistic Regression, Decision Tree and Random Forest.
- Numeric and categorical preprocessing is held inside scikit-learn pipelines and fitted on training rows only.
- Candidate selection uses validation macro-F1; the selected candidate is evaluated on the final test split.
- Validation-only binary alert threshold selection maximises attack recall subject to a configurable benign false-positive-rate cap; the selected threshold is then applied once to final test data.
- Metrics include accuracy, macro precision/recall/F1, confusion matrix, per-class metrics, benign false-positive rate and false alerts per 10,000 benign rows.
- Synthetic-data unit tests cover baseline selection, unseen categories, benign-label validation, explicit feature exclusions, invalid splits and infinite-value handling. Synthetic results are software tests, not research findings.
- Django production configuration hardened: DEBUG defaults to false, production requires a real secret key, host/CORS/CSRF settings are environment-configurable, secure cookies and baseline security headers are configured, and API throttling is enabled.
- Local versus production environment setup documented.
- CI includes Django deployment security checks using production-like environment settings.

## Verified in GitHub Actions

- Security-hardening workflow run 34 passed all three jobs, including Django production security checks: https://github.com/Moana-star/SentinelAI/actions/runs/46895107259
- Baseline implementation and test workflow run 37 passed all three jobs: https://github.com/Moana-star/SentinelAI/actions/runs/46895799055
- A follow-up hardening change for string-label compatibility and all-empty feature columns is in the latest code; its new CI run is pending and must be checked before calling that revision verified.

## Not yet completed or verified

- No benchmark dataset has been downloaded, inspected, or approved for the actual research experiment.
- No real-dataset model has been trained; no intrusion-detection performance metrics are available.
- The current splitter is row-stratified; duplicate-flow, capture-group and time-based leakage checks remain dataset-specific work.
- Probability calibration has not been implemented; the threshold operates on model scores/probabilities and is not claimed to be calibrated.
- No controlled memory benchmark or deployment-grade inference benchmark has been produced.
- No authenticated analyst workflows or database models have been implemented.
- No file-upload or batch-detection endpoint exists yet.
- No SHAP integration exists yet.
- No deployment has been configured.

## Next implementation milestones

1. Verify the latest ML pipeline and validation-threshold CI run.
2. Obtain and inspect the exact CICIDS2017 labelled CSV file(s) selected for the research.
3. Review duplicate/overlap risks, feature semantics and label mapping for the selected dataset.
4. Implement dataset-specific leakage checks and validation-only threshold tuning.
5. Run recorded baseline experiments and false-alert/resource analyses on the real benchmark.
6. Implement database-backed dataset runs, alerts, investigations, and audit trail.
7. Integrate per-event explainability and independent dataset evaluation.
8. Complete the final research report, security review, accessibility review, and technical defence.
9. Configure and deploy the verified application to Vercel, then run production smoke and security tests.
