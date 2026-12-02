# SentinelAI machine-learning workspace

This workspace contains the research code for data inspection, preparation, model training, evaluation, explainability, and inference.

The implemented tools inspect labelled CSV files, create reproducible row-level splits, and run an initial baseline comparison. They do not silently edit the source dataset or claim that a dataset is suitable simply because it can be read.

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

The tool reports file size, SHA-256 checksum, row and column counts, column names, class distribution, missing values, numeric infinite values, basic readiness checks, and conservative feature-schema risk flags. The schema audit highlights likely identifiers, timestamps, endpoint/capture context and possible target proxies for manual review. It never automatically drops columns and does not claim a flagged feature is definitely leakage. It reads the CSV in chunks to reduce memory pressure.

## 3. Create a reproducible split

The splitting helper returns row positions for training (70%), validation (15%), and final testing (15%). It uses stratification and a fixed random seed by default.

```python
import pandas as pd
from sentinelai_ml.splitting import create_stratified_split

flows = pd.read_csv("flows.csv")
split = create_stratified_split(flows["Label"], random_state=42)
```

This is a row-level split, not a group-aware or time-aware split. Investigate duplicate flows, capture groups, time dependencies and target-proxy features before treating results as independent.

## 4. Run baseline model experiments

The first experiment compares Logistic Regression, Decision Tree and Random Forest. Numeric features are median-imputed and standardised; categorical features are mode-imputed and one-hot encoded. All learned preprocessing is inside a scikit-learn Pipeline and is fitted on training rows only.

The candidate with the highest validation macro-F1 is selected. A binary alert threshold is then selected on validation data only: it maximises attack recall subject to a configured maximum benign false-positive rate (default 1%). Only after both selections are complete is the selected candidate evaluated on the final test split. The summary reports multiclass accuracy, macro precision/recall/F1, confusion matrix, per-class results, plus binary alert precision/recall/F1, benign false-positive rate and false alerts per 10,000 benign rows. Fit and prediction timings are also recorded.

Example:

```python
import json
import pandas as pd

from sentinelai_ml.experiments import run_baseline_experiment
from sentinelai_ml.splitting import create_stratified_split

flows = pd.read_csv("flows.csv")
target = flows["Label"]
# Review and explicitly exclude identifiers, timestamps and target proxies
# after examining the selected dataset's documentation and schema.
features = flows.drop(columns=["Label"])
split = create_stratified_split(target, random_state=42)

result = run_baseline_experiment(
    features,
    target,
    split,
    benign_label="BENIGN",
    excluded_columns=(),
    random_state=42,
    n_estimators=150,
    max_benign_fpr=0.01,
)

with open("baseline-results.json", "w", encoding="utf-8") as file:
    json.dump(result["summary"], file, indent=2)

print(result["summary"]["selected_model"])
print(result["summary"]["final_test_results"])
```

**Important:** replace `BENIGN` with the exact benign label used by the selected dataset. Do not assume label spelling or feature meanings. Review identifiers, flow IDs, timestamps, duplicate records, capture-session relationships and features that may encode the target before training. Pass reviewed exclusions through `excluded_columns`.

The experiment uses synthetic data in unit tests only. No benchmark result is claimed until the pipeline has been run against a documented real dataset. Timing from a local experiment is not a controlled deployment benchmark. The alert threshold is selected using validation data and is not probability-calibrated. The false-positive-rate cap is a research setting: justify it in the methodology, report the achieved validation and test false-alert rates, and do not change it after inspecting test results.

## 5. Research safeguards

- Keep the downloaded source dataset unchanged.
- Record source, version, licence, download date, checksum and selected filenames.
- Confirm label meanings and feature semantics using dataset documentation.
- Investigate duplicates and overlapping captures before splitting.
- Fit learned preprocessing on training data only.
- Use validation data for candidate selection and threshold tuning.
- Use the final test set only for the final evaluation.
- Do not publish metrics until they have been produced by recorded experiments.
