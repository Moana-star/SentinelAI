# SentinelAI machine-learning workspace

This workspace contains the research code for data inspection, preparation, model training, evaluation, explainability, and inference.

The implemented tools inspect labelled CSV files in chunks, create reproducible row-level splits, and run a baseline comparison. They do not silently edit the source dataset or claim that a dataset is suitable simply because it can be read.

## 1. Install dependencies

Use a separate Python environment for ML work. From the repository root:

```powershell
cd ml
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[test]"
```

## 2. Inspect a dataset

Place the dataset on your computer. Large benchmark files are intentionally excluded from Git.

For a CICIDS-style file whose target column is named `Label`:

```powershell
python scripts/inspect_dataset.py "C:\path\to\your\flows.csv" --target Label --output ..\research\experiment_logs\dataset-inspection.json
```

The tool reports file size, SHA-256 checksum, row and column counts, column names, class distribution, missing values, numeric infinite values, basic readiness checks, and conservative feature-schema risk flags. The schema audit highlights likely identifiers, timestamps, endpoint/capture context and possible target proxies for manual review. It never automatically drops columns and does not claim a flagged feature is definitely leakage. It reads the CSV in chunks to reduce memory pressure.

## 3. Review flagged features

Before training, create a UTF-8 JSON file containing a decision and research rationale for every column flagged by the schema audit. Use the exact source column names. For example:

```json
{
  "Flow ID": {
    "decision": "exclude",
    "reason": "Unique flow identifier; excluded to reduce memorisation and split-overlap risk."
  },
  "Timestamp": {
    "decision": "exclude",
    "reason": "Capture chronology requires a separate time-aware evaluation protocol."
  }
}
```

Allowed decisions are `keep` and `exclude`. Every flagged column must have a non-empty rationale. Missing decisions, unknown columns, or invalid actions stop the experiment. Kept columns remain in the model; excluded columns are recorded in the run manifest. Unflagged columns remain included by default, so review feature meanings using the dataset documentation rather than treating the automated flags as exhaustive.

## 4. Run and save a recorded experiment

Run from the repository root after installing the package from `ml`:

```powershell
python ml/scripts/run_experiment.py "C:\path\to\your\flows.csv" --target Label --benign-label BENIGN --decisions "C:\path\to\feature-decisions.json" --dataset-name CICIDS2017 --dataset-version "MachineLearningCSV" --source-url "https://www.unb.ca/cic/datasets/ids-2017.html" --licence "Record the applicable dataset terms" --download-date 2026-12-02
```

Replace the target and benign label with the exact values in the selected CSV. Record the real dataset version, source, licence/terms and date you downloaded it. Do not copy the example licence text as if it were a verified licence statement.

The runner:
- performs chunked inspection and stops if basic target-label checks fail;
- verifies that the CSV schema and row count remain unchanged between inspection and training load;
- requires documented decisions for every schema warning;
- creates a reproducible 70/15/15 stratified row split;
- fits preprocessing on training rows only, selects models and tunes the alert threshold on validation rows, and evaluates the selected model once on the final test split;
- saves a versioned `.joblib` model and a JSON run manifest under `research/artifacts/` by default;
- records source provenance, original-file SHA-256, feature decisions, split seed/counts, selected model, metrics, timings and model-artifact checksum.

The original CSV is never modified. The full CSV is loaded into memory for training after inspection; ensure the machine has sufficient RAM. No rows are silently sampled. Keep generated artifacts private and out of Git. Only load joblib files from trusted sources because deserialisation can execute code.

## 5. Research safeguards and interpretation

- Keep the downloaded source dataset unchanged.
- Record source, version, licence, download date, checksum and selected filename.
- Confirm label meanings and feature semantics using dataset documentation.
- Investigate duplicates and overlapping captures before splitting.
- The current splitter is row-stratified, not group-aware or time-aware. The runner does not prove that related flows or capture sessions are separated.
- Fit learned preprocessing on training data only.
- Use validation data for candidate selection and threshold tuning.
- Use the final test set only for the final evaluation.
- Do not publish metrics until they have been produced by recorded experiments and leakage risks have been reviewed.

The experiment uses synthetic data in unit tests only. No benchmark result is claimed until the pipeline has been run against a documented real dataset. Timing from a local experiment is not a controlled deployment benchmark. The alert threshold is selected using validation data and is not probability-calibrated. The false-positive-rate cap is a research setting: justify it in the methodology, report achieved validation and test false-alert rates, and do not change it after inspecting test results.
