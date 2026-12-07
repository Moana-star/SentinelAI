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
5. Verify current dataset licence/terms from the official source. The mirror
   metadata uses the non-specific value `other`; SentinelAI must not invent a
   licence or assume redistribution rights.
6. Run the workflow again with mode **experiment**, supplying the reviewed
   feature-decision JSON and verified terms statement.

The repository includes an initial, documented feature review at
`research/experiment_logs/cicids2017-ddos-feature-decisions.json`. It excludes
`Destination Port` from the primary model because it is scenario-sensitive
endpoint context, and excludes `Fwd Header Length.1` because direct comparison
of the pinned file showed it is identical to `Fwd Header Length` in all 225,745
rows. The original CSV is not changed.

The official UNB dataset page states that the dataset is publicly available for
research and that redistribution, republication and mirroring are permitted
provided the dataset and its research paper are cited. The workflow records
that statement as the dataset terms, rather than assigning an unrelated
open-source software licence.

The experiment uses the reproducible training/validation/test pipeline and
optionally adds XGBoost to Logistic Regression, Decision Tree and Random Forest.
It records ROC-AUC, PR-AUC, per-class metrics, confusion matrix, validation-only
threshold selection, prediction throughput, runtime environment and bounded
SHAP explanations for held-out test rows. Results are still not publication-
ready until capture/session, duplicate-flow and temporal leakage risks have
been reviewed.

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
