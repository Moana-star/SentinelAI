# CICIDS2017 benchmark acquisition

SentinelAI includes a reproducible GitHub Actions acquisition workflow for a real,
labelled CICIDS2017 flow CSV. Raw data is deliberately kept out of Git.

## Selected first benchmark file

- Dataset: CICIDS2017, Friday afternoon DDoS scenario
- File: `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`
- Target column: `Label`
- Expected benign label: `BENIGN`
- Mirror file size shown by Hugging Face: 77.1 MB
- SHA-256 pinned by the mirror file page:
  `6ff1580f5f81c0ae28a26f7631721018577f5f7c5e0feac28b795fcfe7b411ee`
- Official dataset information: https://www.unb.ca/cic/datasets/ids-2017.html
- Download mirror: https://huggingface.co/datasets/c01dsnap/CIC-IDS2017
- Exact file: https://huggingface.co/datasets/c01dsnap/CIC-IDS2017/blob/main/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv

The mirror's file page reports the exact size and SHA-256. The acquisition script
rejects the download if its checksum differs. The official UNB/CIC page remains
the dataset authority; the Hugging Face copy is a transport mirror.

## Run it

1. Open GitHub → Actions → **CICIDS2017 benchmark acquisition and experiment**.
2. Run the workflow with mode **inspect**.
3. Download the generated artifact. It contains the original CSV, its provenance
   manifest and the actual schema/class-distribution inspection report.
4. Review every flagged feature against dataset documentation and the research
   protocol. Create explicit JSON decisions with a reason for each flagged field.
5. Review the official UNB page's dataset availability and citation instructions. Do not infer a general commercial-use licence or redistribution permission beyond the publisher's explicit terms.
6. Review the recorded result and its limitations before presenting metrics as research findings.

The repository includes an initial, documented feature review at
`research/experiment_logs/cicids2017-ddos-feature-decisions.json`. It excludes
`Destination Port` from the primary model because it is scenario-sensitive
endpoint context, and excludes `Fwd Header Length.1` because direct comparison
of the pinned file showed it is identical to `Fwd Header Length` in all 225,745
rows. The original CSV is not changed.

The official UNB dataset page describes the dataset as publicly available
for researchers and requests citation of the dataset paper. The page does not
set out an SPDX licence or expressly grant commercial-use, redistribution,
republication or mirroring rights. Treat research availability and citation
guidance as the publisher's stated information; do not claim broader rights
without written clarification from CIC/UNB. This is separate from the licence
for SentinelAI's own source code.

The experiment uses the reproducible training/validation/test pipeline and
optionally adds XGBoost to Logistic Regression, Decision Tree and Random Forest.
It records ROC-AUC, PR-AUC, per-class metrics, confusion matrix, validation-only
threshold selection, prediction throughput, runtime environment and bounded
SHAP explanations for held-out test rows. Results are still not publication-
ready until capture/session, duplicate-flow and temporal leakage risks have
been reviewed.


## Recorded CICIDS2017 experiment

The checksum-pinned Friday DDoS file has been processed using a duplicate-aware
group split. The full run record, held-out metrics, SHAP summary, model hash and
limitations are documented in
[research/results/CICIDS2017-Friday-DDoS-20261207.md](../research/results/CICIDS2017-Friday-DDoS-20261207.md).

The experiment grouped identical retained feature vectors so none crossed the
train, validation and test partitions. The audit still flags repeated feature
groups for human review, and feature grouping does not establish capture- or
session-level independence. Treat the result as exploratory and scenario-
specific, not as a claim of generalisation.

## Independent UNSW-NB15 benchmark

- Official source: https://research.unsw.edu.au/projects/unsw-nb15-dataset
- Published training partition: 175,341 rows
- Published testing partition: 82,332 rows
- Target: `label` (0 = normal, 1 = attack)
- Mirror: `Mouwiya/UNSW-NB15-small`, pinned to revision
  `6f5f54594dfc80c84264aec4c7cc3d9b162f1e2f`
- Training SHA-256:
  `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa`
- Testing SHA-256:
  `734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559`

The official UNSW page grants free use for academic research and requires
citation of the provider-designated papers; commercial use must be agreed with
the authors. SentinelAI does not commit or upload the raw CSV files. The
third-party mirror is used only as a pinned transport copy; its published
checksums verify the downloaded bytes against that mirror revision, not against
a separately signed checksum from UNSW.

The UNSW workflow preserves the official test partition. It creates a
group-aware train/validation split only inside the official training file,
removes exact model-feature duplicates from the training side when those
fingerprints also appear in the untouched official test file, and selects the
alert threshold using validation data only. The official test partition is
used once for final evaluation. The workflow uploads provenance, inspection
reports and experiment artifacts, but not the raw benchmark files.

The UNSW workflow and its result should be treated as pending until the
GitHub Actions run completes and its experiment artifact has been reviewed.
Cite the UNSW-NB15 papers listed on the official UNSW page, including Moustafa
and Slay (MilCIS 2015) and Moustafa and Slay (Information Security Journal,
2016).

## Important scope

This first file is one DDoS scenario from CICIDS2017, not the full dataset and
not an independent-dataset evaluation. It is suitable for an end-to-end binary
BENIGN-versus-DDoS experiment. It does not establish performance on other attack
families or on UNSW-NB15.

Cite the original dataset paper:

Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani. “Toward Generating
a New Intrusion Detection Dataset and Intrusion Traffic Characterization.”
4th International Conference on Information Systems Security and Privacy
(ICISSP), 2018.

Do not commit the CSV, generated model files, credentials or private research
records to the repository.
