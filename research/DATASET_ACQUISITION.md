# Official benchmark dataset acquisition and evaluation plan

**Status checked:** 2026-12-10  
**Project:** SentinelAI  
**Research status:** benchmark files have been inspected and exploratory repeated-seed experiments have completed; provenance, leakage and generalisation limitations remain open.

This document separates the software demonstration sample from the real benchmark datasets and records the current acquisition gates.

## 1. CICIDS2017 — primary flow-classification benchmark

**Publisher:** Canadian Institute for Cybersecurity, University of New Brunswick (UNB)  
**Official dataset page:** https://www.unb.ca/cic/datasets/ids-2017.html  
**Official download form:** https://cicresearch.ca/CICDataset/CIC-IDS-2017/

The publisher describes five days of captured network activity and labelled flow CSVs generated with CICFlowMeter. The dataset includes benign activity and multiple attack scenarios. The official page identifies the machine-learning CSV archive as a downloadable research resource.

### Preferred acquisition

1. Open the official UNB dataset page and follow its **Download this dataset** link.
2. Request the labelled CSV archive intended for machine-learning use (commonly presented as `MachineLearningCSV.zip`). Do not download the multi-gigabyte raw PCAP captures for the initial flow-based experiment.
3. Retain the original ZIP unchanged. Record the publisher, exact archive/file names, date obtained, file size, applicable terms and SHA-256.
4. Extract the CSV files into a local, ignored directory such as:
   `research/datasets/raw/CICIDS2017/`
5. Inspect each candidate CSV independently. Do not concatenate the days until headers, label names, duplicated rows, capture/time fields and schema compatibility have been checked.

### Access attempt recorded on 2026-12-04

The official download page was opened. Its form displayed a server-error message while requesting first name, last name, email, organisation/company, job title and country. No file download was exposed during this attempt. No details were submitted and no third-party mirror was substituted. The user must complete the publisher's form when it is functioning.

### Required citation

Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani. “Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.” 4th International Conference on Information Systems Security and Privacy (ICISSP), 2018.

## 2. UNSW-NB15 — independent dataset evaluation candidate

**Publisher:** UNSW Canberra  
**Official dataset page:** https://research.unsw.edu.au/projects/unsw-nb15-dataset

The official page describes 2,540,044 records across four CSV files, 49 features, nine attack categories, and a supplied training/testing partition (175,341 training records and 82,332 testing records). It links to a UNSW-hosted SharePoint folder.

### Preferred acquisition

1. Open the official UNSW dataset page and follow its source-file link.
2. Use the official supplied `UNSW_NB15_training-set.csv` and `UNSW_NB15_testing-set.csv` if access is granted and the files are available. Also obtain the feature-description file so column meanings can be reviewed.
3. Keep the original training and testing files separate. Do not merge them and then create a new random split.
4. Record the publisher, exact file names, date obtained, sizes, SHA-256 checksums and applicable academic-use terms.
5. Keep the files under a local ignored directory such as:
   `research/datasets/raw/UNSW-NB15/`

### Access attempt recorded on 2026-12-04

The official UNSW page linked to its SharePoint source folder. The link redirected to Microsoft account sign-in; no unauthenticated direct file download was available in this session. No unofficial mirror was substituted.

### Terms and citation

The official page states that free use is granted for academic research and commercial use must be agreed with the authors. Re-check the publisher's current terms before use outside academic research.

Cite Nour Moustafa and Jill Slay, “UNSW-NB15: a comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set),” Military Communications and Information Systems Conference (MilCIS), 2015, and the additional papers requested on the official dataset page.

## 3. Local file inspection commands

Run these from the repository root after installing the ML workspace:

```powershell
cd ml
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[test]"
cd ..
```

Inspect each downloaded CICIDS2017 CSV separately. Confirm the exact target header from the file before running the command; `Label` is a common header in the CICFlowMeter machine-learning CSVs, but the actual file must be checked.

```powershell
python ml/scripts/inspect_dataset.py "research/datasets/raw/CICIDS2017/your-file.csv" --target Label --output "research/experiment_logs/cicids-inspection.json"
python ml/scripts/audit_dataset.py "research/datasets/raw/CICIDS2017/your-file.csv" --target Label --output "research/experiment_logs/cicids-leakage-review.json"
```

For UNSW-NB15, first inspect the exact header and label semantics. The supplied files may contain both a categorical attack label and a binary label. Do not choose one by assumption:

```powershell
python ml/scripts/inspect_dataset.py "research/datasets/raw/UNSW-NB15/UNSW_NB15_training-set.csv" --target attack_cat --output "research/experiment_logs/unsw-training-inspection.json"
python ml/scripts/inspect_dataset.py "research/datasets/raw/UNSW-NB15/UNSW_NB15_testing-set.csv" --target attack_cat --output "research/experiment_logs/unsw-testing-inspection.json"
```

If the target column is not exactly `attack_cat`, use the actual column name reported by the CSV header. The target must have at least two non-empty classes for the current inspector to mark it ready.

## 4. Research gates before any benchmark metrics

The current experiment runner uses a stratified row-level 70/15/15 split. Its duplicate, group and timestamp checks are diagnostics; they do **not** implement group-aware or time-aware splitting. It also expects one CSV and creates its own split; it does not yet consume an externally supplied, untouched test file as a separate final holdout.

Therefore:

- Do not run the current row-split runner on merged CICIDS2017 days and call the result leakage-free.
- Do not pass the UNSW-NB15 training and testing files through the current runner as if it were an official fixed-split evaluation.
- First inspect the source documentation and exact feature semantics; identify capture/session grouping and timestamp fields; review duplicates and possible label proxies.
- Implement and test a dataset-appropriate split protocol (including a true external holdout path for UNSW-NB15) before reporting independent-dataset generalisation.
- Document every keep/exclude feature decision with a research rationale.
- Keep all benchmark source data and generated model artifacts out of Git. The repository's ignore rules are intended to prevent committing large/raw dataset files.

## 5. Current status — updated 2026-12-10

The 4 December access attempts above are historical records, not the current acquisition status.

| Item | Current evidence |
|---|---|
| Synthetic demonstration CSV | Available; explicitly not a benchmark |
| CICIDS2017 Friday-afternoon DDoS subset | 225,745 rows inspected in the production intake audit on 9 December; source file came through a third-party Hugging Face mirror, so exact byte-for-byte provenance against the UNB original remains unresolved |
| UNSW-NB15 partitions | 175,341 training rows and 82,332 official test rows evaluated; the supplied test partition was kept separate from threshold tuning |
| CICIDS2017 repeated-seed experiment | Seeds 42, 43 and 44 completed; mean held-out macro-F1 0.999910 on one DDoS scenario |
| UNSW-NB15 repeated-seed experiment | Seeds 42, 43 and 44 completed; mean held-out macro-F1 0.873037; mean thresholded benign false-positive rate 4.0036% |
| Feature and label review | Partial; duplicate features, infinite values, port/scenario association and source-level overlap still require review |
| Capture/session/time-independent evaluation | Not established; the current general experiment runner uses row-stratified splits and does not prove capture/session/time independence |
| Commercial reuse / redistribution terms | Not established for CICIDS2017; verify publisher terms before redistribution or commercial use |

The recorded repeated-seed results and their limitations are documented in [the benchmark report on the main branch](https://github.com/Moana-star/SentinelAI/blob/main/research/results/REPEATED-SEED-BENCHMARKS-20261208.md). These are exploratory experiments, not independent replications or evidence of live-network detection performance.

### Required remaining work

1. Record and verify the exact CICIDS2017 mirror repository, revision, file name and SHA-256 against the publisher's original distribution. Do not describe the mirror file as byte-for-byte official unless the hashes match.
2. Investigate the 2,633 duplicate rows in the CICIDS2017 subset, remove the duplicate header feature only through a documented feature decision, and handle infinite values using training-only preprocessing.
3. Run a with/without Destination Port comparison under a defensible capture-, session- or time-aware split where source metadata permit.
4. Preserve the UNSW-NB15 official test partition; do not use it for feature selection or threshold tuning.
5. Report class-wise metrics and false-alert burden alongside macro-F1. The UNSW false-positive rate remains materially above the 1% validation target.
6. Confirm dataset terms with the publishers before redistribution or commercial use.

**Research status is exploratory, not fully validated.** Dataset intake and repeated-seed execution are evidence of pipeline operation; they do not establish leakage-free generalisation, commercial-use permission, or production network-detection effectiveness.
