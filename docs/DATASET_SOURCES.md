# SentinelAI dataset sources and acquisition guide

This guide explains where researchers obtain the public CSV datasets used in SentinelAI research. SentinelAI does **not** sell, host, or supply these third-party datasets. Obtain them from the original publishers and follow the current access, citation and licence/terms instructions.

> **Start with one dataset.** For the first end-to-end exercise, use one labelled CICIDS2017 scenario CSV. Complete its provenance, inspection, research audit and approval before registering another dataset.

## 1. Recommended public sources

### CICIDS2017 — recommended first exercise

- **Publisher:** Canadian Institute for Cybersecurity, University of New Brunswick.
- **Official source:** https://www.unb.ca/cic/datasets/ids-2017.html
- **Download:** follow the publisher's current link to the `MachineLearningCSV` archive, if it is still offered. Extract it locally; do not upload the ZIP archive.
- **Suggested first file:** `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`
- **Common target column:** `Label`. Confirm the exact header in the downloaded file.
- **Scope:** this is one Friday-afternoon DDoS scenario, not the complete CICIDS2017 collection and not evidence of performance across every attack type.

**Acquisition procedure**

1. Open the official UNB page and read its dataset description, access instructions, citation and current terms.
2. Follow the official download link for the MachineLearningCSV archive, if available.
3. Save the archive locally, extract it, and select the suggested scenario CSV.
4. Preserve the original CSV unchanged.
5. Record the archive name, exact CSV filename, download date, source URL and SHA-256 checksum.
6. Inspect the header and confirm the target column is exactly `Label`.
7. Keep the publisher's citation information with the file.

Research availability and citation instructions are not a blanket commercial-use or redistribution licence. Obtain clarification from the publisher before commercial use or redistribution if the terms do not expressly permit it.

### TON_IoT — IoT/IIoT research

- **Publisher:** UNSW Canberra.
- **Official source:** https://research.unsw.edu.au/projects/toniot-datasets
- **Download:** select the processed **network-traffic CSV** collection relevant to the research question.
- **Target column:** inspect the documentation and header for the exact selected file. Do not assume every TON_IoT CSV uses the same target name or label encoding.

**Acquisition procedure**

1. Open the official UNSW project page.
2. Read the collection description and identify the network-traffic subset.
3. Follow the publisher's current download instructions and select the relevant processed CSV.
4. Download and retain the documentation for that exact subset.
5. Record the dataset version, filename, split, target column, label meanings, source URL and download date.
6. Review the applicable terms and citation requirements.
7. Preserve the original and calculate its SHA-256 checksum.

TON_IoT includes network traffic, operating-system data and IoT/IIoT telemetry. A sensor or operating-system file is not automatically a network-flow dataset. Confirm the selected collection's schema and terms.

### UNSW-NB15 — independent network benchmark

- **Publisher:** UNSW Canberra.
- **Official source:** https://research.unsw.edu.au/projects/unsw-nb15-dataset
- **Download:** obtain the official training and testing CSV partitions and accompanying feature/label documentation.
- **Common binary target:** `label`; `attack_cat` is a separate attack-category field. Confirm the exact headers and meanings.
- **Protocol:** preserve the official train/test partitions. Do not merge them and randomly repartition the combined data for the primary evaluation.

**Acquisition procedure**

1. Open the official UNSW-NB15 page.
2. Read the dataset description, feature documentation, access conditions and citation instructions.
3. Download the official train and test CSV files and documentation.
4. Save the partitions separately and record each filename and checksum independently.
5. Confirm the target and label meanings from the documentation.
6. Review the current terms. UNSW's published information distinguishes academic research access from commercial use; obtain the required agreement before commercial use.
7. Preserve the official test partition for final evaluation.

## 2. Select and verify the correct CSV

Before uploading, confirm that:

- the file is a CSV intended for network intrusion-detection research;
- it contains labelled observations and a documented target column;
- the publisher documentation explains the target and label meanings;
- you know whether it is a complete collection, one scenario or one official partition;
- the dataset version and exact source are known;
- current terms permit your intended use;
- you can record the download date and calculate a SHA-256 checksum.

Do not use an arbitrary Kaggle, Hugging Face, GitHub or other mirror as if it were the original publisher. If a mirror is used, record its exact URL, repository revision and file hash. Do not claim byte-for-byte original provenance until verified against the publisher's source.

## 3. Preserve the source and record provenance

Recommended local structure:

```text
SentinelAI-Research/
├── CICIDS2017/
│   ├── original/
│   ├── publisher-docs/
│   ├── working-copies/
│   └── checksums/
├── TON-IoT/
│   ├── original/
│   ├── publisher-docs/
│   ├── working-copies/
│   └── checksums/
└── UNSW-NB15/
    ├── original/
    ├── publisher-docs/
    ├── working-copies/
    └── checksums/
```

For each file, record publisher, official URL, mirror URL/revision if applicable, dataset version, exact filename, download date and timezone, target and label meanings, terms checked, citation, SHA-256, and every transformation or derived file.

On Windows PowerShell:

```powershell
Get-FileHash ".\\Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv" -Algorithm SHA256
```

Keep the original read-only where practical. Perform cleaning or transformations on a separate working copy and document the script, parameters and output checksum. Never overwrite the source file.

Do not commit datasets, private network captures, evidence files, credentials or access tokens to the public Git repository.

## 4. Register the CSV in SentinelAI

After the source and file have been checked:

1. Sign in and open **Datasets**.
2. Choose the matching source category. Use **Other** only if the publisher is not represented by the available options.
3. Give the record a descriptive name including dataset, scenario/partition and version.
4. Select one CSV from the local `original` folder. Do not upload the ZIP archive.
5. Enter the exact target column from the CSV header.
6. Add the publisher URL, citation, terms/licence notes and download date wherever the form provides fields.
7. Submit once and wait for inspection to finish.
8. Confirm the recorded filename, row count, feature count, labels and checksum where shown.
9. Continue to **Dataset Research Audit**. Registration and basic checks do not constitute research approval.

For UNSW-NB15, preserve the official train/test files and document the intended protocol. Do not silently combine them. If the current intake supports only one CSV per record, ask the research administrator how to represent the partitions before uploading; do not invent a workflow.

## 5. Billing does not provide datasets

The **Billing** page manages SentinelAI plan access and feature entitlements. It is not a dataset marketplace, data broker or download service.

- Obtain CICIDS2017, TON_IoT and UNSW-NB15 from their original publishers, not by paying SentinelAI.
- A public dataset download does not require a SentinelAI paid subscription.
- Start with the Community plan and check the current in-app entitlements.
- Upgrade only if a SentinelAI feature you need is restricted by the current plan.
- Check the live price, billing period, amount and terms before payment; displayed prices and entitlements may change.
- For M-Pesa, use only the official in-app payment flow. Never disclose your PIN or OTP.
- A pending or failed payment is not an active subscription. Wait for server-side verification and confirm the entitlement in Billing.
- Do not pay simply to obtain a public CSV or complete basic dataset intake.

## 6. Research and safety

Use datasets only within the publisher's terms and any applicable institutional approval. Do not upload private organisational traffic, personal information or third-party evidence without documented authority. Treat every CSV as untrusted input and never execute content from a dataset.

A successful upload, structural inspection or model prediction does not establish that a dataset is leakage-free or that a detected record is a confirmed incident. Follow the [end-to-end user guide](USER_GUIDE.md) for research audit, human approval, worker verification, experiment evaluation, alert review, investigation and reporting.

## 7. Publisher references

- Canadian Institute for Cybersecurity, University of New Brunswick — CICIDS2017: https://www.unb.ca/cic/datasets/ids-2017.html
- UNSW Canberra — TON_IoT: https://research.unsw.edu.au/projects/toniot-datasets
- UNSW Canberra — UNSW-NB15: https://research.unsw.edu.au/projects/unsw-nb15-dataset

Revisit the publisher page before each new study because download links, terms, versions and citation guidance can change.
