# SentinelAI synthetic network-flow demonstration sample

<badge not used>

## Status and intended use

**DATA CLASSIFICATION: SYNTHETIC DEMONSTRATION DATA — NOT A BENCHMARK DATASET**

This small, deterministic CSV is included to let developers verify CSV upload, schema inspection, label handling, dashboard previews and the end-to-end demonstration path before official benchmark data is acquired.

- 180 synthetic flow records: 60 BENIGN, 40 DoS, 40 DDoS and 40 PortScan.
- CICFlowMeter-inspired numeric feature names and a `Label` target column.
- No packet captures, real IP addresses, personal data or records from real network traffic.
- Values are programmatically constructed examples. They are not copied from CICIDS2017, UNSW-NB15 or any other published dataset.
- The class patterns are intentionally simple and may be trivially separable. **Do not use this file to report model accuracy, compare algorithms, claim generalisation, or support research conclusions.**

## Files

- `sentinelai_synthetic_flows.csv` — small sample for upload and pipeline smoke tests.
- `PROVENANCE.md` — explicit provenance and limitations.

## Inspect locally

From the repository root, after installing the ML workspace dependencies:

```powershell
python ml/scripts/inspect_dataset.py research/datasets/demo/sentinelai_synthetic_flows.csv --target Label --output research/experiment_logs/synthetic-demo-inspection.json
```

The expected basic checks are: 180 rows, 19 columns, no missing target labels, two or more classes, and a successful CSV parse. A successful inspection means only that the file passes basic structural checks.

## Optional pipeline smoke test

The file has no flagged identifier/timestamp columns, so it does not require feature-review decisions for this demonstration. If you run the experiment runner, mark the run and every exported report as synthetic demonstration only. Never mix these records with real CICIDS2017 or UNSW-NB15 data.

## Official research datasets remain separate

- CICIDS2017: https://www.unb.ca/cic/datasets/ids-2017.html
- UNSW-NB15: https://research.unsw.edu.au/projects/unsw-nb15-dataset

Download the official labelled CSVs from their publishers, retain their original files and provenance, and run the dataset-specific leakage and feature-semantics review before research experiments.
