# SentinelAI Project Status

Last updated: 2 December 2026.

## Completed

- Public GitHub repository established on `main`.
- Project README, research question, initial architecture, research plan, security requirements, test plan and dataset provenance guidance documented.
- Root ignore rules and environment-variable templates added; private uploaded datasets and generated model/data artifacts are excluded from Git.
- Django REST Framework backend with environment-based production security settings, API throttling, credentialed CORS and CSRF-aware session authentication.
- Server-side roles implemented for Administrator, Security Analyst and Research Evaluator, with a management command to create the role groups.
- Database models and migrations implemented for dataset records, detection-run records, alerts, investigations and audit events. Dataset research approval is a separate state, and detection runs are blocked until approval.
- Role-protected APIs implemented for overview counts, dataset records, queued runs, alerts, investigations and read-only audit history.
- Audit events are generated for dataset uploads, administrative dataset approval, run queueing, alert status changes and investigation creation/updates. Destructive API methods are disabled for core records; manual alert creation and manual admin creation/deletion of core records are blocked; audit history is read-only through the API and Django admin.
- Authenticated, CSRF-protected session login/logout and session-status endpoints implemented and tested.
- Bounded CSV upload endpoint implemented. It stores original files under a private, non-served media directory and computes SHA-256 while streaming.
- Dataset status distinguishes basic structural validation from separate research approval. An authorised administrator must review feature semantics and leakage risks before approving a dataset; approval changes are audited, and detection runs are blocked until approval.
- CSV upload inspection checks UTF-8 parsing, non-empty and unique headers (including punctuation-normalised duplicates), target-column presence, malformed rows, missing target labels and class distribution without loading the whole file into memory.
- Dataset validation status means only that basic CSV structure and target-label checks passed. It does not mean the feature set is clean, leakage-free or approved for research training.
- React/Vite analyst interface connected to the authenticated API for login/logout, overview counts, CSV upload and registry, queued run records, alert review, investigations and audit history.
- Explainability and model-evaluation screens clearly state that they are not connected until validated model artifacts and real experiments exist.
- Chunked ML CSV inspector implemented with checksums, class counts, missing values, numeric infinities and conservative feature-schema risk flags.
- Reproducible two-stage stratified train/validation/test row splitter implemented, with validation and disjoint/exhaustive index checks.
- Baseline ML experiment pipeline implemented for Logistic Regression, Decision Tree and Random Forest. Preprocessing is fitted on training rows only; candidate selection uses validation macro-F1.
- Validation-only binary alert threshold selection maximises attack recall subject to a configurable benign false-positive-rate cap; the selected threshold is then applied once to final test data.
- Metrics include accuracy, macro precision/recall/F1, confusion matrix, per-class metrics, benign false-positive rate and false alerts per 10,000 benign rows.
- New offline experiment runner records source/version/licence/download date, file checksum, manual feature decisions, split metadata, selected model and measured results. It saves a versioned joblib model and JSON run manifest; all flagged schema columns require an explicit keep/exclude decision with a written rationale.
- The runner checks that the CSV schema and row count have not changed between inspection and training load, and does not silently sample rows or modify the source file.
- Synthetic unit tests cover ML utilities, runner decision validation and artifact/provenance persistence, schema audit, upload validation, role permissions, session CSRF protection and analyst workflow APIs. Synthetic test results are software verification, not research findings.
- CICIDS2017 and UNSW-NB15 source guidance documented. The current tabular-flow design does not require downloading PCAP captures.

## Verified in GitHub Actions

- Security-hardening workflow run 34 passed all three jobs, including Django production security checks: https://github.com/Moana-star/SentinelAI/actions/runs/46895107259
- Baseline ML pipeline run 41 and threshold test run 42 passed all three jobs: https://github.com/Moana-star/SentinelAI/actions/runs/46896047821 and https://github.com/Moana-star/SentinelAI/actions/runs/46896065859
- Feature-schema audit and benchmark-source milestone run 51 passed all three jobs: https://github.com/Moana-star/SentinelAI/actions/runs/46896672315
- Authenticated analyst API, migration checks, session/CSRF tests, React production build and ML test suite passed together in run 79: https://github.com/Moana-star/SentinelAI/actions/runs/46898528309
- CSV upload API, frontend upload integration and all three CI jobs passed together in run 99: https://github.com/Moana-star/SentinelAI/actions/runs/46899249540
- Punctuation-normalised CSV header validation passed in run 103: https://github.com/Moana-star/SentinelAI/actions/runs/46899395472.
- Authenticated CSV-only dataset registration, server-controlled provenance, explicit research approval gating, trusted model-only alert creation, admin approval auditing and the corresponding UI/API tests passed all three jobs in run 133: https://github.com/Moana-star/SentinelAI/actions/runs/46900387184.
- The latest documentation-only status update passed all three CI jobs in run 135: https://github.com/Moana-star/SentinelAI/actions/runs/46900573339.

## Not yet completed or verified

- No real CICIDS2017 or UNSW-NB15 benchmark CSV has been uploaded or inspected in this project.
- No real-dataset model has been trained; no intrusion-detection performance metrics or research findings are available.
- The current splitter is row-stratified; duplicate-flow, capture-group and time-based leakage checks remain dataset-specific work.
- Dataset upload inspection is structural only. Numeric cleaning, feature semantics, duplicate analysis, target-proxy review and human research approval remain outstanding; the application now requires that approval before queuing a run.
- Detection-run records can be queued, but background model execution and saved-model inference are not connected to the API.
- SHAP global and per-event explanations are not integrated.
- Controlled memory, latency and throughput benchmarks have not been produced.
- Independent-dataset evaluation has not been run.
- Production private object storage, PostgreSQL hosting, deployment and production smoke/security testing are not configured.

## Next implementation milestones

1. Review a real labelled CICIDS2017 CSV selected for the research; record provenance, checksum, exact labels and feature semantics.
2. Implement dataset-specific duplicate, capture and temporal leakage checks, and justify the final split design.
3. Connect the approved training experiment to a reproducible background job and persist versioned model artifacts and measured results.
4. Add a controlled inference execution service and create alert records only from actual model predictions.
5. Integrate SHAP explanations for supported model/input combinations and clearly label explanations as model-behaviour evidence, not causal proof.
6. Evaluate the final protocol on the independent UNSW-NB15 dataset with transparent feature/label mapping limitations.
7. Measure memory, latency, throughput and false alerts under controlled conditions; complete ablations and the research report.
8. Configure durable private object storage, PostgreSQL and a Python-compatible backend host; deploy only after end-to-end and security verification.
