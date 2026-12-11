# SentinelAI User Guide: From Public CSV to an Auditable Investigation

This guide is the recommended end-to-end route for a new researcher or analyst using SentinelAI. Follow the stages in order. Do not skip dataset provenance, research approval, worker checks, or the human review of alerts.

**Application:** [SentinelAI](https://sentinelai-878qe681p-naom6083-2980.vercel.app/)  
**Repository:** [Moana-star/SentinelAI](https://github.com/Moana-star/SentinelAI)

> **Important scope:** SentinelAI analyses labelled network-flow CSV records and helps analysts review model-generated signals. A benchmark CSV is historical research data; it is not a live feed from your organisation. SentinelAI does not, by itself, monitor a live network, prove that a person or device is malicious, or automatically block traffic.

## 1. Prepare your research workspace

1. Open the application and register or sign in using an account you control.
2. Complete account recovery details carefully and use an email address you can access.
3. A newly registered account may have the limited **Research Evaluator** role. This is not the same as Security Analyst or Administrator. Ask the workspace owner/authorised administrator to grant the role required for your work; never try to bypass role controls.
4. Use a separate account for each person. Do not share passwords or M-Pesa PINs.
5. Start on **Overview**. Record the initial dataset, approval, run, alert and investigation counts. Check API/database status and note whether the ML worker is verified. A healthy API does not prove the background worker is running.

## 2. Obtain a legitimate labelled CSV

Download datasets from the original research publisher, not from an unknown file-sharing site or an unverified re-upload. Follow the publisher's citation, access and licence/terms instructions. A dataset being downloadable for research does not automatically grant commercial-use or redistribution rights.

### Recommended first dataset: CICIDS2017

- Publisher: Canadian Institute for Cybersecurity, University of New Brunswick.
- Official project page: https://www.unb.ca/cic/datasets/ids-2017.html
- Download the publisher's **MachineLearningCSV** archive (if the publisher page still offers it), extract it locally, and begin with:
  `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`
- Expected target/label field in this CSV: `Label`.
- The file represents one Friday-afternoon DDoS scenario. It is not the whole CICIDS2017 dataset and should not be described as proof of general performance across all attacks.
- Read the publisher's current citation and terms before using or redistributing the data. Do not assume commercial permission.

### Independent IoT dataset: TON_IoT

- Publisher: UNSW Canberra.
- Official project page: https://research.unsw.edu.au/projects/toniot-datasets
- Choose the processed **network traffic** CSV relevant to network intrusion detection. Do not download every raw sensor, operating-system and network collection unless your research specifically needs them.
- Inspect the exact file documentation to identify the target column, label encoding, split/version and licence/terms. Do not assume every TON_IoT CSV uses the same label field.
- Record the original source URL and cite the TON_IoT dataset publication as instructed by UNSW.

### Independent network benchmark: UNSW-NB15

- Publisher: UNSW Canberra.
- Official project page: https://research.unsw.edu.au/projects/unsw-nb15-dataset
- Obtain the official training and testing CSV partitions and the accompanying feature/label documentation.
- The binary `label` field is commonly used for normal-versus-attack classification; `attack_cat` is a separate attack-category field. Confirm the exact headers in the downloaded files.
- Preserve the official train/test partition. Do not randomly merge and reshuffle the official test file into training.
- UNSW's published terms distinguish free academic research use from commercial use, which requires agreement with the authors. Check the current terms directly with the publisher.

### Keep the original data intact

Create a local folder for each source:

```text
SentinelAI-Research/
├── CICIDS2017/
│   ├── original/
│   ├── publisher-docs/
│   └── checksums/
├── TON-IoT/
│   ├── original/
│   ├── publisher-docs/
│   └── checksums/
└── UNSW-NB15/
    ├── original/
    ├── publisher-docs/
    └── checksums/
```

For every file, record: publisher, official URL, exact filename, download date (with timezone), dataset/version, target column and label meanings, licence/terms checked, citation, any archive name, and SHA-256 checksum. Keep a read-only original and work on a copy. Do not edit headers, delete rows, impute values or rebalance the original file before recording its original checksum. Do not commit datasets, private evidence, credentials or large raw files to Git.

On Windows PowerShell, calculate a checksum with:

```powershell
Get-FileHash .\Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv -Algorithm SHA256
```

If the archive contains multiple CSVs, do not upload the whole archive. Select one documented CSV for one clearly named experiment. For a dataset with official train/test partitions, preserve and document both files and the intended protocol.

## 3. Follow the application pages in this order

### Stage A — Overview: establish the baseline

1. Open **Overview**.
2. Record the current counts: registered datasets, basic checks passed, approved datasets, detection runs, open alerts and investigations.
3. Read the service indicators: API, database, ML worker and last successful job.
4. Note any warning. If the worker is not verified, do not queue a costly experiment yet.
5. Treat this as the before-state against which you will later explain what changed.

### Stage B — Datasets: register one source file

1. Open **Datasets** and choose the dataset-registration/upload action.
2. Select the matching source category (for example, CICIDS2017); use **Other** only when the source is not one of the listed choices.
3. Give the record a descriptive name including dataset, scenario and version, e.g. `CICIDS2017 — Friday Afternoon DDoS — original CSV`.
4. Upload the selected labelled CSV from your local `original` folder.
5. Enter the exact target column from the file. Do not guess it. Check the CSV header first.
6. Add the publisher URL, citation, licence/terms notes, download date and version wherever the form provides fields.
7. Submit once and wait for inspection to finish. Confirm the recorded row count, feature count, labels, filename and checksum.
8. If the upload fails, check file size/format and the exact target-column spelling; do not silently change the original file to make it pass.

Register one dataset at a time. Do not upload the same file repeatedly to create artificial experiments.

### Stage C — Dataset Research Audit: understand data quality and leakage risks

1. Open **Dataset Research Audit** and select the newly registered dataset.
2. Run or open its audit report.
3. Review every finding: exact duplicate rows, repeated feature vectors, conflicting-label groups, duplicate headers, missing values, infinite numeric values, suspicious identifier/context fields and feature relationships where available.
4. Open the finding details and record the counts and exact column names in your research notes.
5. Decide how each flagged feature or duplicate group should be handled, with a reason and evidence. A flagged field is not automatically wrong; a repeated row is not automatically safe to delete.
6. Distinguish exact full-row duplicates from repeated feature vectors that exclude the target. Check whether identical feature vectors have conflicting labels.
7. Consider capture, host, time, session, flow and scenario leakage. A CSV-only audit cannot prove that records are independent across all these dimensions.
8. Preserve the source file. Record any proposed exclusions or transformations as a separate, reproducible experiment decision.

**Do not proceed just because basic checks passed.** Basic validation means the file passed structural checks; it does not mean the dataset is research-approved or leakage-free.

### Stage D — Research approval: obtain the human decision

1. Ask the authorised dataset reviewer/administrator to inspect the provenance, licence, target definition, audit findings and feature decisions.
2. Provide the original publisher page and citation, the checksum, the exact file/version and the intended research use.
3. Resolve every required review item. The reviewer should record why the dataset is suitable, what limitations remain and which feature decisions are accepted.
4. Only an authorised role may approve the dataset. Do not ask an ordinary researcher to bypass this control.
5. Confirm the dataset's status visibly changes to approved before creating a run.

### Stage E — System Health: confirm execution readiness

1. Open **System Health**.
2. Check API and PostgreSQL status.
3. Check the ML worker's heartbeat/readiness and the last successful job. If the worker says **Not verified**, treat it as unknown—not healthy.
4. Ask the platform operator to restore/verify the worker before queueing. A successful web/API response alone does not prove the worker can train a model.
5. Confirm private file storage and required services are available for the environment being used.

### Stage F — Detection Runs: create a reproducible experiment

1. Open **Detection Runs** and choose the approved dataset.
2. Select an available model version and record the model/configuration.
3. Enter the exact benign/normal label as it appears in the CSV.
4. Enter the dataset version/archive, official source URL, licence/terms and download date.
5. Complete the feature-review decisions for every flagged field. Use the exact CSV column name, choose keep or exclude, and explain why. Never invent a reason or blindly copy decisions from another dataset.
6. Confirm the target is not included as a model input. Exclude identifiers or post-event/target-derived fields when justified and documented.
7. Check the split strategy, seed, preprocessing and threshold policy shown by the application or experiment configuration.
8. Review the complete experiment summary before queueing. Queue only once the approval, worker, provenance and feature-review gates are satisfied.
9. Record the run ID. Wait for the background worker to complete; do not interpret a queued status as a completed run.

### Stage G — Model Evaluation: decide whether the model is useful

1. Open **Model Evaluation** and select the completed production workspace run—not a CI benchmark card.
2. Review confusion matrix and per-class precision, recall and F1.
3. Inspect false positives and false negatives, especially the benign false-positive rate.
4. Review ROC-AUC/PR-AUC only where the class distribution and evaluation protocol make them meaningful.
5. Record the held-out split, seed, threshold-selection method, dataset version and limitations.
6. Do not tune a threshold on the final test set. Choose it using training/validation data, then evaluate once on an untouched test set.
7. Do not claim that a high score on one scenario proves generalisation to other networks or attack types.

### Stage H — Model Comparison: compare only like with like

1. Open **Model Comparison** after at least two suitable completed runs exist.
2. Compare models on the same dataset version, same target definition, same split protocol and comparable preprocessing.
3. Review false-positive rate, per-class metrics, latency and resource use—not just accuracy.
4. Do not rank models trained on different datasets or incompatible splits as if it were a fair head-to-head test. Use cross-dataset evaluation as a separate generalisation study.

### Stage I — Explainability: inspect why the model signalled

1. Open **Explainability** and select a completed run or supported alert explanation.
2. Review the local explanation for an individual prediction and the global feature-importance summary.
3. Check whether the influential fields are plausible, stable and available at the time a real detection would be made.
4. Investigate suspicious reliance on identifiers, ports, timestamps, capture artefacts or target-derived fields.
5. Treat SHAP as an explanation of model behaviour, not proof of causation or proof that a device is compromised.

### Stage J — Threat Alerts: triage model-generated signals

1. Open **Threat Alerts** after a completed production run has generated persisted alerts.
2. Sort/filter by severity and status; open an alert and inspect the associated dataset, run, prediction and explanation.
3. Check the original record and surrounding context. Verify the evidence independently where possible.
4. Mark uncertainty honestly. A model alert is a lead for investigation, not a confirmed incident.
5. If there are no alerts, do not create fake ones; check whether a production run completed and whether its threshold generated any persisted alerts.

### Stage K — Investigations: document the human response

1. Open an alert and create an investigation/case using the application's case workflow.
2. Add a concise case title, initial assessment and reason for opening it.
3. Assign the case only to an authorised analyst.
4. Add a timeline of actions, observations, evidence references and decisions. Use private evidence upload only where enabled and approved.
5. Do not upload credentials, unnecessary personal data or evidence you are not authorised to retain.
6. Record containment/escalation recommendations separately from actions actually performed. SentinelAI does not execute network blocking.
7. Update status and outcome only when supported by evidence; close the case with a clear rationale.

### Stage L — Threat Analytics: review the accumulated picture

1. Open **Threat Analytics** after alerts and cases have been persisted.
2. Review totals, severity distribution, investigation status and trends over time.
3. Check that the date range and filters match the question you are answering.
4. Explain small-sample limitations. Empty charts mean no matching saved records, not that the wider network is safe.

### Stage M — Audit Trail: verify accountability

1. Open **Audit Trail**.
2. Confirm dataset registration, audit, approval, run, alert and case actions appear with actor and timestamp.
3. Check that the sequence matches the work performed and that role-sensitive actions were done by authorised users.
4. Treat the audit history as an accountability record; do not edit or fabricate events.

### Stage N — Research Reports: export the evidence package

1. Open **Research Reports** after the relevant audit/run/alerts/cases exist.
2. Export the experiment metrics, alert register, audit events, numeric audit and audit findings as needed.
3. Export the full audit JSON when a machine-readable record is required.
4. Use print/save PDF for a readable report, and include the dataset citation, checksum, experiment configuration, split protocol, limitations and human conclusions.
5. Label CI benchmark outputs as CI/exploratory evidence. Do not present them as production workspace experiments.
6. Check every exported file before sharing it; remove private or sensitive evidence that recipients are not authorised to see.

## 4. Billing, plans and access

The **Billing** page manages SentinelAI account entitlements. **It is not a dataset marketplace and does not provide or download CICIDS2017, TON_IoT or UNSW-NB15 CSV files.** Obtain those files from their original publishers using Section 2, regardless of whether your account is on a free or paid plan.

1. Open **Billing** to view the current plan, status, available plan options and payment history.
2. The Community plan is the starting/free tier shown by the application. Check the live page for the exact features and limits currently available to your account.
3. The page has displayed Researcher pricing of **KSh 500 for 30 days (monthly)** and **KSh 5,000 for one year (annual)**. Prices and entitlements can change; rely on the current in-app checkout summary before deciding.
4. Upgrade only if you need a feature or entitlement that the current plan does not provide. Read the plan description, billing period, total amount and renewal/expiry terms before proceeding.
5. If you choose an M-Pesa payment, use only the official in-app payment flow. Check the displayed amount and phone number before accepting the STK push on your own device. Never tell anyone your M-Pesa PIN or share an OTP.
6. Wait for the server-side payment verification and for Billing to show the updated status/entitlement. A pending or failed transaction is not an active subscription. Do not pay again immediately if a transaction is pending; refresh/check its status or contact the platform administrator/support.
7. Review payment history for failed, pending and successful transactions. Do not treat a browser redirect or a payment prompt alone as proof that the plan activated.
8. Do not make a payment merely to complete a dataset exercise. First establish whether the Community plan already permits the steps you need. If a feature is restricted, document the restriction and ask the workspace owner before purchasing.
9. Institution plans or custom arrangements should be discussed with the platform owner; do not assume they are available in self-service Billing.

## 5. Completion checklist

A reproducible SentinelAI research exercise should leave behind:

- [ ] Original publisher CSV and documentation retained unchanged.
- [ ] Source URL, citation, licence/terms, download date and SHA-256 recorded.
- [ ] Dataset registered once, with the exact target column and inspection summary.
- [ ] Research audit reviewed; duplicate, label, feature and leakage limitations documented.
- [ ] Human approval recorded by an authorised reviewer.
- [ ] ML worker readiness confirmed before queueing.
- [ ] Experiment configuration, seed, split, features and threshold policy recorded.
- [ ] Completed production run evaluated on held-out data.
- [ ] Model comparison uses compatible protocols.
- [ ] Explanations reviewed as model behaviour, not causality.
- [ ] Alerts triaged by a human; cases and evidence handled with appropriate access controls.
- [ ] Analytics, audit trail and report exports checked.
- [ ] Billing reviewed only if needed; no payment treated as a prerequisite for obtaining public CSVs.

## 6. Troubleshooting and research integrity

- **Dataset is awaiting approval:** this is an intentional human-review gate. Provide the reviewer with source, licence, checksum and audit findings.
- **Worker not verified:** do not queue a run. Ask the operator to verify the separate worker and its access to private storage/database.
- **No alerts appear:** check for a completed production run and its threshold. CI benchmark results do not automatically create workspace alerts.
- **No investigations or analytics:** these pages reflect persisted workspace records; empty pages are expected before a run generates alerts and a human opens cases.
- **Payment is pending/failed:** check the transaction status in Billing; do not assume access was granted and do not repeatedly initiate payment.
- **A CSV fails inspection:** check its format, encoding, header row, exact target field and file-size limits. Keep the original and document any conversion as a separate derived file.

For security incidents, use approved organisational incident-response procedures and verify findings with independent telemetry. Never use SentinelAI or public benchmark data to test a network without explicit authorisation.
