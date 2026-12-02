# SentinelAI machine-learning workspace

This workspace contains the research code for data inspection, preparation, model training, evaluation, explainability, and inference.

The first tool inspects a labelled CSV in chunks. It does not silently edit the source file or claim that a dataset is suitable simply because it can be read.

## 1. Install dependencies

Use a separate Python environment for ML work. From the repository root:

```powershell
cd ml
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

## 2. Inspect a dataset

Place the dataset on your computer. Large benchmark files are intentionally excluded from Git.

For a CICIDS-style file whose target column is named `Label`:

```powershell
python scripts/inspect_dataset.py "C:\path\to\your\flows.csv" --target Label --output ..\research\experiment_logs\dataset-inspection.json
```

The tool reports file size, SHA-256 checksum, row and column counts, column names, class distribution, missing values, numeric infinite values, and basic readiness checks. It also flags when feature cleaning is required.

It reads the CSV in chunks to reduce memory pressure. The default chunk size is 50,000 rows and can be changed with `--chunk-size`.

## 3. Run tests

```powershell
pip install pytest
$env:PYTHONPATH = "src"
python -m pytest
```

## Research safeguards

- Keep the downloaded source dataset unchanged.
- Record its source, version, licence, download date and selected filenames.
- Confirm the label column and meaning with the dataset documentation.
- Investigate duplicates and overlapping captures before splitting.
- Fit all learned preprocessing on training data only.
- Never use the final test set to select models or thresholds.
- Do not publish metrics until they have been produced by recorded experiments.
