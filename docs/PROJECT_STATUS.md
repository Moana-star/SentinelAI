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
- Dataset upload validation now includes conservative identifier/timestamp/endpoint/target-proxy feature flags for manual review. These flags do not automatically remove columns and do not establish that the data is leakage-free.
- Queue requests require explicit benign label, provenance, and keep/exclude decisions with research rationales for all flagged columns; configuration is type-checked and bounded server-side.
- Administrator research approval now requires a stored uploaded CSV, passed structural/label checks and non-empty human review notes; approval status changes are audited.
- Model-generated alert evidence (run, row reference, predicted class, score, severity and explanation) is read-only through the analyst API and Django admin; analysts can update alert workflow status only.
- React/Vite analyst interface connected to the authenticated API for login/logout, overview counts, CSV upload and registry, queued run records, alert review, investigations and audit history.
- Explainability and model-evaluation screens read completed run summaries and model-generated alert explanations; they remain empty until a real dataset is processed.
- Chunked ML CSV inspector implemented with checksums, class counts, missing values, numeric infinities and conservative feature-schema risk flags.
- Reproducible two-stage stratified train/validation/test row splitter implemented, with validation and disjoint/exhaustive index checks.
- Baseline ML experiment pipeline implemented for Logistic Regression, Decision Tree and Random Forest. Preprocessing is fitted on training rows only; candidate selection uses validation macro-F1.
- Validation-only binary alert threshold selection maximises attack recall subject to a configurable benign false-positive-rate cap; the selected threshold is then applied once to final test data.
- Metrics include accuracy, macro precision/recall/F1, confusion matrix, per-class metrics, benign false-positive rate and false alerts per 10,000 benign rows.
- New offline experiment runner records source/version/licence/download date, file checksum, manual feature decisions, split metadata, selected model and measured results. It saves a versioned joblib model and JSON run manifest; all flagged schema columns require an explicit keep/exclude decision with a written rationale.
- The runner checks that the CSV schema and row count have not changed between inspection and training load, and does not silently sample rows or modify the source file.
- Separate Django management-command worker claims queued runs outside HTTP requests, verifies dataset approval and SHA-256 before execution, runs the offline experiment, reloads the saved model artifact, and predicts only on the held-out test partition.
- Model artifacts are persisted through Django private file storage and their stored SHA-256 is checked. Run summaries retain experiment provenance, metrics, threshold, feature decisions and worker status.
- SHAP explanations are generated using a bounded training-only background sample. The worker stores top per-alert feature contributions and a bounded-sample mean-absolute-SHAP summary; at most 100 highest-scoring test alerts are persisted per run.
- Alerts include a one-based source CSV data-row reference, predicted attack class, uncalibrated `1 - P(benign)` score, documented heuristic severity band and SHAP explanation. They are test-benchmark decision-support signals, not live network detections.
- Frontend queue form captures run provenance and feature decisions, displays schema flags, and renders completed-run metrics and SHAP summaries.
- Synthetic unit tests cover worker execution, model artifact persistence, checksum validation and explained-alert creation using a mocked SHAP explainer. Synthetic test results are software verification, not research findings.
- CICIDS2017 and UNSW-NB15 source guidance documented. The current tabular-flow design does not require downloading PCAP captures.


- Dataset-specific leakage diagnostics added: repeated full records and feature vectors, cross-split feature-duplicate groups, optional group-identifier overlap and timestamp parsing/range/order checks. The standalone CLI emits a JSON report without modifying source data and warns that it loads the CSV into memory.
- Synthetic tests cover duplicate vectors spanning splits, repeated group identifiers, temporal range ordering, invalid split coverage and JSON serialisation. These are software tests only; no real benchmark CSV has been audited.

- Leakage audit implementation, experiment-manifest integration, CLI options and runner regression tests passed the complete CI workflow in run 202 (43 ML tests, Django API tests and React production build): https://github.com/Moana-star/SentinelAI/actions/runs/46921162034.

## Verified in GitHub Actions

- Security-hardening workflow run 34 passed all three jobs, including Django production security checks: https://github.com/Moana-star/SentinelAI/actions/runs/46895107259
- Baseline ML pipeline run 41 and threshold test run 42 passed all three jobs: https://github.com/Moana-star/SentinelAI/actions/runs/46896047821 and https://github.com/Moana-star/SentinelAI/actions/runs/46896065859
- Feature-schema audit and benchmark-source milestone run 51 passed all three jobs: https://github.com/Moana-star/SentinelAI/actions/runs/46896672315
- Authenticated analyst API, migration checks, session/CSRF tests, React production build and ML test suite passed together in run 79: https://github.com/Moana-star/SentinelAI/actions/runs/46898528309
- CSV upload API, frontend upload integration and all three CI jobs passed together in run 99: https://github.com/Moana-star/SentinelAI/actions/runs/46899249540
- Punctuation-normalised CSV header validation passed in run 103: https://github.com/Moana-star/SentinelAI/actions/runs/46899395472.
- Authenticated CSV-only dataset registration, server-controlled provenance, explicit research approval gating, trusted model-only alert creation, admin approval auditing and the corresponding UI/API tests passed all three jobs in run 133: https://github.com/Moana-star/SentinelAI/actions/runs/46900387184.
- Worker integration, model artifact storage/checksum verification, frontend SHAP/evaluation views and real SHAP binary/multiclass synthetic integration tests passed all three CI jobs in run 183 (38 ML tests passed): https://github.com/Moana-star/SentinelAI/actions/runs/46918366706.
- The latest full CI run, including queue configuration bounds, alert evidence immutability, dataset approval requirements, Django tests, React production build and SHAP-enabled ML tests, passed all three jobs in run 192: https://github.com/Moana-star/SentinelAI/actions/runs/46918856727.

## Not yet completed or verified

- No real CICIDS2017 or UNSW-NB15 benchmark CSV has been uploaded or inspected in this project.
- No real-dataset model has been trained; no intrusion-detection performance metrics or research findings are available.
- The current splitter remains row-stratified. Automated duplicate-vector, optional group-overlap and timestamp diagnostics are implemented and recorded in experiment manifests; the real dataset's group definitions and scientifically appropriate final split still require human review.
- Dataset upload inspection is structural only. Numeric cleaning, feature semantics, duplicate analysis, target-proxy review and human research approval remain outstanding; the application now requires that approval before queuing a run.
- The backend worker integration test uses a mocked SHAP explainer for deterministic workflow testing; separate ML integration tests exercise the real optional SHAP library on synthetic binary and multiclass sklearn pipelines. A real-benchmark SHAP smoke test remains outstanding.
- The worker processes held-out rows from a labelled benchmark; it is not a live packet/flow ingestion service and has no online inference endpoint.
- Controlled memory, latency and throughput benchmarks have not been produced.
- Independent-dataset evaluation has not been run.
- Production private object storage, PostgreSQL hosting, deployment and production smoke/security testing are not configured.

## Next implementation milestones

1. Review a real labelled CICIDS2017 CSV selected for the research; record provenance, checksum, exact labels and feature semantics.
2. Upload and inspect a real labelled CICIDS2017 CSV; identify exact capture/group/timestamp columns from its documentation and run the new leakage audit.
3. Decide and justify whether row-, group- or time-aware evaluation is scientifically appropriate for that exact file; document manual findings and any protocol changes.
4. Run the worker on the real approved CICIDS2017 CSV and inspect model results, stored artifact integrity, alerts and real SHAP outputs; do not use synthetic metrics as research findings.
5. Smoke-test the optional SHAP library against each supported selected estimator and document its output shape and runtime.
6. Evaluate the final protocol on the independent UNSW-NB15 dataset with transparent feature/label mapping limitations.
7. Measure memory, latency, throughput and false alerts under controlled conditions; complete ablations and the research report.
8. Configure durable private object storage, PostgreSQL and a Python-compatible backend/worker host; deploy only after end-to-end and security verification.
