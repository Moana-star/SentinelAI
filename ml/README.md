# SentinelAI machine-learning workspace

This workspace contains the research code for data inspection, preparation, model training, evaluation, explainability, and inference.

The first tools inspect labelled CSV files and create reproducible row-level train/validation/test splits. They do not silently edit the source file or claim that a dataset is suitable simply because it can be read.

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

## 3. Create a reproducible split

The splitting helper returns row positions for training (70%), validation (15%), and final testing (15%). It uses stratification and a fixed random seed by default.

```python
import pandas as pd
from sentinelai_ml.splitting import create_stratified_split

flows = pd.read_csv("flows.csv")
split = create_stratified_split(flows["Label"], random_state=42)

train_rows = flows.iloc[split["train"]]
validation_rows = flows.iloc[split["validation"]]
test_rows = flows.iloc[split["test"]]

print(split["row_counts"])
print(split["class_counts"])
```

The helper validates missing/blank labels, class count, split fractions, and that the resulting indices are disjoint and exhaustive. Save the returned metadata with the experiment record.

**Important research limitation:** this is a stratified row-level split. It does not prevent leakage from duplicate flows, related capture sessions, temporal dependencies, or target-encoding features. Those must be investigated using the selected dataset's structure before treating results as independent. Keep the final test set untouched during model selection and threshold tuning.

## 4. Run tests

From the repository root:

```powershell
pip install -e "ml[test]"
python -m pytest ml/tests -q
```

## Research safeguards

- Keep the downloaded source dataset unchanged.
- Record its source, version, licence, download date and selected filenames.
- Confirm the label column and meaning with the dataset documentation.
- Investigate duplicates and overlapping captures before splitting.
- Fit all learned preprocessing on training data only.
- Use validation data for model selection and threshold tuning.
- Use the final test set only for the final evaluation.
- Do not publish metrics until they have been produced by recorded experiments.
