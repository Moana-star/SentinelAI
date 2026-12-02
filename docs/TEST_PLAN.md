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

## Current status

Only the initial Django health endpoint test has been authored. Additional tests will be added as features are implemented. Tests are not described as passing until executed in CI or a documented local environment.
