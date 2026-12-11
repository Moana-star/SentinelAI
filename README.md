# SentinelAI

**Explainable and resource-efficient machine-learning network intrusion detection.**

> Detect smarter. Explain every alert. Prioritise what matters.

SentinelAI is a research-led network intrusion detection project. It is intended to analyse labelled network-flow records, identify potentially malicious activity, explain model predictions, and help a human analyst review and document alerts.

**Research title:** Design and Implementation of an Explainable and Resource-Efficient Machine Learning-Based Network Intrusion Detection System for Reducing False Security Alerts.

## Start here: user and researcher guide

New users should follow the [SentinelAI end-to-end user guide](docs/USER_GUIDE.md). It explains where to obtain legitimate public CSV datasets from their original publishers, how to preserve provenance and checksums, and how to use every application page in the correct order—from Overview and dataset registration through research approval, worker checks, detection, evaluation, explainability, alert triage, investigations, analytics, audit history and report exports. It also explains Billing, plan entitlements and M-Pesa payment safety.

**Important:** Billing does not supply datasets. Download CICIDS2017, TON_IoT or UNSW-NB15 from the official publisher pages linked in the guide. A paid plan is not a substitute for dataset provenance, research approval or a verified ML worker. Start with one dataset and complete its review before registering another.

## Research question

Can an explainable, resource-efficient intrusion detection system reduce false security alerts while maintaining strong detection performance across different network intrusion datasets?

## Project objectives

1. Review relevant intrusion-detection, class-imbalance, threshold-selection, and explainable-AI research.
2. Build a reproducible data-processing and model-evaluation pipeline.
3. Compare suitable machine-learning baselines on public labelled network-flow datasets.
4. Investigate validation-based threshold selection and class-imbalance strategies to manage false alerts.
5. Provide per-prediction and global explanations using SHAP where technically appropriate.
6. Measure inference latency, throughput, and resource use on documented hardware.
7. Build a dashboard and analyst workflow that presents predictions as decision support, not proof of malicious activity.

## Planned technology

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, CSS |
| API/backend | Django, Django REST Framework |
| ML and data | Python, scikit-learn, XGBoost, Pandas, NumPy |
| Imbalance handling | imbalanced-learn |
| Explainability | SHAP |
| Database | PostgreSQL |
| Charts | Recharts |
| Testing | pytest, Django tests, Postman |
| Version control | Git and GitHub |

Local development may use SQLite where appropriate; the deployed application is configured for PostgreSQL. The production database connection and migrations have been verified separately from the ML benchmark workflows.

## Benchmark datasets and acquisition

- **Primary benchmark:** CICIDS2017, using the Friday afternoon DDoS labelled-flow CSV (225,745 rows). Checksum-pinned, duplicate-aware exploratory runs have completed. See the [initial CICIDS2017 run record](research/results/CICIDS2017-Friday-DDoS-20261207.md), the [latest rerun record](research/results/CICIDS2017-Friday-DDoS-20261207-rerun.md), and the [controlled repeated-seed results](research/results/REPEATED-SEED-BENCHMARKS-20261208.md).
- **Independent benchmark:** UNSW-NB15, using the supplied training and official testing partitions. The completed exploratory run preserves the official test partition, removes exact feature overlaps from the training side, performs group-aware train/validation splitting, and evaluates the official external test partition. See the [UNSW-NB15 run record](research/results/UNSW-NB15-20261207.md).

See [CICIDS2017 benchmark acquisition](docs/BENCHMARK_ACQUISITION.md). Both acquisition workflows pin source revisions and verify SHA-256 values. Raw benchmark files are not committed to Git; the UNSW workflow also excludes raw source CSVs from uploaded artifacts.

For the exploratory CICIDS2017 CI benchmark, the documented feature review excludes the exact duplicate `Fwd Header Length.1` field and scenario-sensitive `Destination Port` from that experiment's primary model; the source file is preserved unchanged. This experiment is separate from the production dataset registration, which remains unapproved and has not been modified by the intake audit. The official UNB page describes CICIDS2017 as publicly available for researchers and requests citation, but does not expressly state commercial-use or redistribution rights. UNSW grants free academic research use; commercial use requires agreement by the authors.

## Current platform capabilities

- Private CSV upload, structural inspection, provenance and checksum recording.
- Versioned dataset research audits for exact duplicate rows, feature-only duplicates and label conflicts, duplicate headers, numeric infinities and destination-port distributions; reports remain advisory and require human review.
- Human-reviewed dataset approval before experiments can be queued.
- Separate worker-driven model training, held-out inference and bounded SHAP explanations.
- Logistic Regression, Decision Tree and Random Forest baselines, with optional XGBoost.
- Alert review, analyst investigations and immutable application audit history.
- Owner-scoped records; Research Evaluators have read-only access and administrators control approval and role assignment.
- Model evaluation and comparison, ROC-AUC/PR-AUC where valid, per-class metrics, confusion matrices and throughput.
- Threat analytics, research-report exports, browser print-to-PDF reports and system-health checks.
- Administrator user/group management through Django admin.

See [Security and privacy requirements](docs/SECURITY_AND_PRIVACY.md) and [Production operations](docs/PRODUCTION_OPERATIONS.md).

## Research integrity

**Production CICIDS2017 intake audit — 9 December 2026:** the registered Friday-afternoon DDoS CSV was inspected in the production worker (audit version 2). All 225,745 rows were examined. The audit found 2,633 exact duplicate full rows and 2,633 repeated feature vectors, with zero conflicting-label duplicate rows or groups. `Fwd Header Length.1` exactly matched `Fwd Header Length` in all 225,745 rows. No numeric missing values were found; `Flow Bytes/s` and `Flow Packets/s` each contained 34 infinite values. `Destination Port` showed a strong scenario association: port 80 contained 128,024 DDoS and 8,927 BENIGN rows, while the most frequent ports 53 and 443 contained BENIGN rows only. The dataset remains **validated, not research-approved**. No feature was automatically removed and the audit did not train a model. These findings require documented feature handling and stronger capture/session/time-aware evaluation before a research run.

The CICIDS2017 Friday DDoS and UNSW-NB15 official-partition experiments have completed in GitHub Actions and are documented as exploratory run records. Neither is independently audited. CICIDS2017's unusually high scores must not be generalized beyond its single DDoS scenario; on UNSW-NB15, the validation false-positive cap did not transfer unchanged to the official test partition. These CI experiments are not production workspace registrations. We will not claim guaranteed protection or live-network effectiveness. Model predictions are decision-support signals; a human analyst must assess the surrounding evidence.

To reduce evaluation leakage:
- Split data before fitting preprocessing steps.
- Keep resampling confined to training data.
- Select thresholds using validation data, not the final test set.
- Check for duplicate or overlapping records across splits.
- Document the split strategy and dataset limitations.
- Report per-class performance as well as aggregate metrics.

## Account access and recovery

SentinelAI supports username/password sign-in, public account registration, and email-based password recovery. New registrations receive only the **Research Evaluator** role; analyst and administrator privileges must be granted separately by an authorised administrator. Passwords are validated with Django's configured password validators and stored using Django's password hashing.

Password reset uses Django's time-limited, single-use reset tokens. Configure the following secrets in the production hosting environment before enabling email recovery: `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, and `FRONTEND_BASE_URL`. Never commit SMTP credentials. The reset-request endpoint returns a generic response to avoid revealing whether an email address is registered.

Optional email verification is controlled by `REQUIRE_EMAIL_VERIFICATION=true`. When enabled, new accounts remain inactive until the user follows a time-limited verification link. The API also provides a generic resend-verification endpoint. Enable this setting only after SMTP delivery has been verified in the target environment.

Institution workspace invitations are email-bound, single-use and expire after seven days. Workspace owners and administrators can list, create and revoke invitations; the invited user must sign in with the matching active account email to accept. Invitation lifecycle actions are written to the audit trail.

Failed sign-in attempts are recorded using keyed fingerprints rather than raw usernames or IP addresses. Login requests are throttled, successful sign-ins are audited, and a changed network fingerprint creates a security notification. These signals are monitoring aids, not proof of account compromise.

See [Vercel deployment and acceptance runbook](docs/VERCEL_ACCEPTANCE_RUNBOOK.md) for preview environment variables, the authenticated ClamAV gateway, evidence purge testing, SMTP, VirusTotal, Daraja sandbox and two-account release acceptance.

## Safety and authorised use

Use public benchmark datasets or traffic collected in a controlled environment with explicit authorisation. Do not capture, inspect, or test networks without permission. The initial project does not automatically block traffic or execute defensive actions on external systems.

## Repository structure

```text
SentinelAI/
├── backend/          # Django REST API and application services
├── frontend/         # React dashboard
├── ml/               # Data preparation, training, evaluation, inference
├── docs/             # Research, architecture, security and user documentation
├── research/         # Experiment records, results, figures and references
├── scripts/          # Reproducible command-line entry points
└── .github/workflows # Continuous integration
```

## Development status

**Current stage — connected research workflow:** authenticated dataset registry, research approval gate, reproducible ML experiment runner, separate background worker, private model artifact storage, held-out test-split prediction records, SHAP explanations, analyst review and audit trail are implemented and covered by CI.

The background worker is started separately from Django HTTP requests. The repository also includes a scheduled GitHub Actions runner that can validate one pending upload and process one approved run every 15 minutes after the production Neon, Django and Vercel Blob secrets are configured. Vercel continues to host the application and API; Railway is not used. See the [backend worker guide](backend/README.md) for the required GitHub environment secrets and verification steps.

For local one-shot worker execution:

```powershell
cd backend
python manage.py process_detection_runs --max-runs 1
```

Install the ML runtime and optional SHAP dependency with `pip install -e "ml[explain]"`. See the [backend worker guide](backend/README.md), [ML workspace guide](ml/README.md), [research plan](docs/RESEARCH_PLAN.md) and [architecture](docs/ARCHITECTURE.md).

**Research boundary:** one real CICIDS2017 Friday DDoS CSV has been processed and evaluated with feature-fingerprint group splitting; the result is recorded but remains subject to dataset-specific review. Both benchmark workflows completed against pinned source revisions; their run manifests and model artifacts are available as short-lived GitHub Actions artifacts. Synthetic CI fixtures verify software behaviour only. The benchmark runs are exploratory and are not yet registered as approved datasets in the production workspace. The worker's alerts are predictions on labelled benchmark records—not live network monitoring or automated blocking. Capture/session/time leakage review and independent replication are still required before publishing generalisation claims.

## Reproducibility

Each experiment records or should record:
- dataset name, source, version, and selected files;
- preprocessing and feature-selection configuration;
- split strategy and random seed;
- model type and hyperparameters;
- threshold-selection procedure;
- evaluation metrics and hardware/software environment.

Large datasets, credentials, local virtual environments, and generated model binaries should not be committed by default. See `.gitignore`.

## License

No open-source license has been selected yet. Until one is added, normal copyright restrictions apply.

## Release verification status — 11 December 2026

The repository has separate production and feature-preview releases. Do not treat them as the same build.

- **Public production:** [https://sentinelai-naom6083-2980.vercel.app](https://sentinelai-naom6083-2980.vercel.app) — Vercel reports READY for `main` commit `a0db69a028bc677b3955d60970d94f6564683722`.
- **Last confirmed READY research-platform preview:** [https://sentinelai-platform-preview-mj62d2sfe-naom6083-2980.vercel.app](https://sentinelai-platform-preview-mj62d2sfe-naom6083-2980.vercel.app) — Vercel reported READY for `feat/professional-research-platform` commit `10f66183c458e96003a0ea73b41b06cb97261f5f`. Subsequent documentation-only audit updates have been committed to the branch; verify a READY deployment for the newest branch head before using it. Preview access remains protected; this is not the public production release.
- **Integration status:** PR [#9](https://github.com/Moana-star/SentinelAI/pull/9) is still open and unmerged. Its branch is substantially diverged from `main`, and GitHub currently reports it as not mergeable. Do not merge or promote it until the histories and changes are reconciled and revalidated.
- **CI evidence:** run [48555104879](https://github.com/Moana-star/SentinelAI/actions/runs/48555104879) passed all five jobs on the preceding application-code commit `6de0ed8606b5c34f7094d2dc46f4e8d05b136e0d`. The newest documentation-only branch head has no matching GitHub Actions run or Vercel deployment record in the checked history. The last confirmed READY preview is commit `774ba835e5b7ea192ca0c487df0dcb3ccd038903` at https://sentinelai-platform-preview-5n2xug1za-naom6083-2980.vercel.app; it predates the final documentation clean-up. Do not describe the latest branch head as deployed until Vercel reports READY for its exact SHA. A separate overview PR #10 has its own passing CI and preview, but it is not part of PR #9.
- **Infrastructure evidence:** the encrypted PostgreSQL backup and isolated restore passed; the private Blob recovery canary passed for synthetic test objects only. This does not prove recovery of user files.
- **Important operational limits:** live email delivery, preview ClamAV gateway and private evidence-store acceptance, VirusTotal provider acceptance, Daraja sandbox lifecycle, two-account isolation/session revocation and independent security review remain incomplete or unverified. Presence of environment-variable metadata is not proof that an integration works.
- **Dataset status:** the production CICIDS2017 Friday DDoS intake audit is complete, but the dataset remains **validated, not research-approved**. Its third-party mirror provenance has not yet been conclusively matched byte-for-byte to the original UNB distribution. The benchmark results remain exploratory and require stronger capture/session/time leakage review.
- **Research boundary:** SentinelAI analyses labelled network-flow datasets and supports human analyst review. It is not a live network sensor or an automated blocking system. Synthetic CI fixtures are software tests, not benchmark evidence.

See [Submission readiness](docs/SUBMISSION_READINESS.md), [Vercel acceptance runbook](docs/VERCEL_ACCEPTANCE_RUNBOOK.md) and [Competition demonstration](docs/DEMO_SCRIPT.md) before presenting or promoting a release.

## First practical research walkthrough — CICIDS2017 Friday DDoS

This is the recommended first end-to-end exercise for a new researcher. Complete the stages in order. Do not skip dataset review or approval, and do not interpret a model prediction as proof of an attack.

**Research question:** Can SentinelAI distinguish benign network flows from DDoS-labelled flows in the selected CICIDS2017 Friday-afternoon scenario?

**Scope:** This exercise uses one labelled CSV file only: `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`. It is a focused benchmark scenario, not the entire CICIDS2017 dataset and not a live-network deployment.

### Stage 1 — Obtain the dataset

1. Open the [official CICIDS2017 dataset page at the University of New Brunswick](https://www.unb.ca/cic/datasets/ids-2017.html).
2. Locate the machine-learning CSV release, commonly named `MachineLearningCSV.zip`.
3. Download only the official archive if your connection and available storage permit. The archive contains multiple CSV files; this exercise needs only the Friday-afternoon DDoS CSV.
4. Extract the archive locally and locate exactly `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`.
5. If the official download is unavailable, do not silently treat a third-party mirror as the publisher. Any mirror copy must be recorded as a mirror, pinned to its exact revision/file, and independently checked against a trusted checksum or source copy before research use.
6. Do not download raw PCAP files for this CSV-based exercise. Do not commit dataset files to Git or upload them to a public repository.

The publisher describes CICIDS2017 as labelled network-flow data and requests citation of the dataset paper. Review the publisher's current terms and citation requirements before use. The official page does not expressly grant unrestricted commercial redistribution rights.

### Stage 2 — Preserve and verify the source file

1. Keep an untouched copy of the downloaded CSV in a local `raw` folder.
2. Do not rename, edit, clean, deduplicate, or overwrite the original.
3. Record the download date, publisher URL, archive/file name, dataset version or source revision, and any mirror details.
4. In Windows PowerShell, calculate the file checksum:

   ```powershell
   Get-FileHash .\Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv -Algorithm SHA256
   ```

5. Save the complete SHA-256 value with the research notes. A checksum identifies the exact file; it does not by itself prove that the file came from the official publisher.
6. Record the local file size and preserve the original archive until the intake review is complete.

Suggested local layout (keep this outside the public Git repository):

```text
sentinelai-research/
└── CICIDS2017/
    ├── raw/
    │   └── Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
    └── notes/
        └── source-and-checksum.txt
```

### Stage 3 — Inspect the CSV before upload

1. Confirm that the file opens as a CSV and that its header row is readable.
2. Confirm the target column exists. CICIDS2017 machine-learning CSVs commonly use `Label`, but verify the actual file rather than assuming.
3. Inspect the distinct label values and their counts. Confirm which exact value represents benign traffic and which represents DDoS traffic. Preserve the original label spelling and case in your notes.
4. Check the row count, column count, duplicate column names, blank values, non-numeric values in numeric fields, and positive/negative infinity values.
5. Review fields that may identify the scenario or leak information, including destination port, flow identifiers, timestamps, IP addresses, and duplicated or derived columns. Do not automatically remove features; document each keep/exclude decision and its rationale.
6. Do not assume the number of rows or columns in another copy will match yours. Record the actual values found in your file.
7. If the file is malformed, truncated, unexpectedly different, or its target labels cannot be confirmed, stop and resolve the source issue before upload.

### Stage 4 — Sign in and register the dataset

1. Open the deployed SentinelAI application and sign in with your own account. If you are new, register an account; new accounts receive the Research Evaluator role until an authorised administrator grants additional privileges.
2. Open **Datasets**.
3. Start a new dataset registration and select the CSV file.
4. Enter the dataset name as CICIDS2017 — Friday Working Hours Afternoon DDoS.
5. Enter the original publisher, official source URL, download date, source/archive version, file name, and SHA-256 checksum.
6. Enter the verified target column and exact benign/attack label values when the form requests them.
7. Complete the upload and wait for the structural inspection to finish. Do not start a detection run at this stage.

### Stage 5 — Review Dataset Research Audit

1. Open **Dataset Research Audit** for the newly registered dataset.
2. Review the full audit, including row and column counts, duplicate rows, repeated feature vectors, conflicting labels, duplicate headers, missing values, infinities, and feature/label relationships.
3. Review any flagged columns individually. For each feature, record whether it is retained or excluded and why.
4. Pay particular attention to duplicated features and scenario-specific identifiers or fields that could make the task artificially easy.
5. Save the audit version and findings. Do not treat the audit as automatic approval or automatic cleaning.
6. If the audit identifies unresolved leakage, data-quality, provenance, or label problems, stop and document the remediation plan before proceeding.

### Stage 6 — Obtain human research approval

1. Ask an authorised administrator or research approver to review the source, licence/terms, checksum, label mapping, audit findings, and feature decisions.
2. Ensure the approval is recorded against the correct dataset version.
3. Do not attempt to bypass the approval gate. If your account cannot approve datasets, request review from an authorised person.
4. Continue only when the dataset is explicitly marked approved for the intended research.

### Stage 7 — Verify the worker and system health

1. Open **System Health**.
2. Confirm the API and PostgreSQL checks are healthy.
3. Confirm that the ML/background worker has a current verified heartbeat or other documented operational check.
4. If the worker is reported as unverified, do not queue a run. A healthy API or a successful page load does not prove that a background worker is available.
5. Confirm private artifact/evidence storage and required environment integrations have been tested in the target environment. Do not expose credentials in screenshots, logs, or documentation.

### Stage 8 — Configure and submit one detection run

1. Open **Detection Runs**.
2. Select the approved CICIDS2017 dataset version.
3. Select an available model/version supported by the deployed application.
4. Enter the exact verified target column and benign label.
5. Confirm the DDoS label mapping and the documented feature review decisions.
6. Record the dataset source, version, licence/terms review, and any required experiment notes.
7. Review the training/validation/test split and leakage controls. Fit preprocessing only on training data; keep resampling inside training data; select thresholds using validation data; reserve the final test set for final evaluation.
8. Submit one run and record its run ID. Queueing means the request was accepted; it does not mean training or evaluation succeeded.

### Stage 9 — Monitor the run

1. Return to **Detection Runs** and open the submitted run.
2. Monitor its status and worker messages until it reaches a terminal state.
3. If it fails, preserve the error and run ID, fix the underlying issue, and retry only after checking whether a partial run or artifact was created.
4. Do not describe a queued, running, or failed experiment as completed.

### Stage 10 — Evaluate the model

1. Open **Model Evaluation** and select the completed run.
2. Review the confusion matrix, precision, recall, F1-score, false-positive rate, ROC-AUC/PR-AUC where valid, and per-class results.
3. Pay particular attention to benign false positives: a high aggregate score can hide an unacceptable alert burden.
4. Record the threshold-selection method, split strategy, random seed, and dataset limitations.
5. Do not compare results across different datasets as if they were a controlled head-to-head test unless the evaluation design supports that comparison.

### Stage 11 — Compare models

1. Open **Model Comparison**.
2. Compare only models evaluated on the same dataset version and compatible splits/metrics.
3. Consider false-positive rate, recall, precision, inference speed, and resource use—not accuracy alone.
4. Record why a model is preferred and the trade-offs involved. Do not select a model solely because it has the highest headline score.

### Stage 12 — Explain model behaviour

1. Open **Explainability** for the completed run.
2. Review the available global and per-record SHAP explanations.
3. Check whether important features are plausible and whether they reflect leakage or dataset-specific shortcuts.
4. Treat SHAP as an explanation of model behaviour, not proof of causation or proof that a flow is malicious.
5. Save the explanation context alongside the experiment record.

### Stage 13 — Review alerts and investigations

1. Open **Threat Alerts** and filter to the completed run.
2. Review each alert's prediction, confidence/score where available, and supporting explanation.
3. Validate suspicious records against the dataset context. A labelled benchmark prediction is not a live security incident.
4. Create an **Investigation** only when there is a reason to document analyst review.
5. Add notes, evidence references, disposition, and timeline updates supported by the available data. Do not invent missing evidence or claim containment actions that SentinelAI did not perform.

### Stage 14 — Review threat analytics

1. Open **Threat Analytics**.
2. Confirm that its charts and counts correspond to persisted runs, alerts, and investigations.
3. Use filters to examine the selected dataset/run where supported.
4. Explain empty charts accurately: no persisted records or no matching records may be the reason. Empty analytics do not demonstrate that a network is secure.

### Stage 15 — Verify the audit trail

1. Open **Audit Trail**.
2. Confirm that dataset registration, audit, approval, run submission/completion, alert review, and investigation actions appear where applicable.
3. Check actor, timestamp, resource, and action details.
4. Report missing or inconsistent events as a verification issue; do not manually describe an action as audited unless the event is present.

### Stage 16 — Produce the research report

1. Open **Research Reports**.
2. Export the experiment metrics, alert register, audit records, and relevant numeric audit findings.
3. Use the full audit JSON or CI benchmark summary only when relevant, and clearly distinguish CI benchmark artifacts from production workspace experiments.
4. Use print/save PDF for a readable report if required.
5. Include the research question, source/provenance, checksum, dataset version, feature decisions, split design, model configuration, metrics, false-positive analysis, limitations, and conclusion.
6. Remove secrets and sensitive personal information before sharing any report.

### Stage 17 — Review Billing without confusing it with data access

1. Open **Billing** to inspect the current plan and entitlement information.
2. Public dataset downloads come from their publishers; SentinelAI Billing does not sell or supply CICIDS2017, TON_IoT, or UNSW-NB15.
3. Do not pay for a plan simply to download a public dataset. Check the application's current plan terms for any platform-specific features or usage limits.
4. Do not initiate a real payment during a research walkthrough. Use a properly isolated sandbox for payment testing.
5. Never share an M-Pesa PIN, one-time password, or payment secret. A displayed payment status is not proof of entitlement unless the backend has verified it.

### Completion checklist

A first experiment is ready to report only when all applicable items are evidenced:

- [ ] Source and dataset terms reviewed; citation recorded.
- [ ] Original CSV preserved and SHA-256 recorded.
- [ ] Target column and exact label values verified.
- [ ] Dataset inspection and research audit reviewed.
- [ ] Feature keep/exclude decisions documented.
- [ ] Human approval recorded for the exact dataset version.
- [ ] Background worker and required storage verified.
- [ ] Detection run completed successfully and run ID recorded.
- [ ] Held-out evaluation and false-positive analysis reviewed.
- [ ] Model comparison and explainability interpreted cautiously.
- [ ] Alerts and investigations reviewed by a human.
- [ ] Audit trail and report exports checked.
- [ ] Limitations and reproducibility details included in the report.

**Stop conditions:** Do not proceed to training if provenance or label mapping is uncertain, the audit has unresolved critical findings, research approval is absent, or the background worker is unverified. Do not claim live monitoring, automatic blocking, incident containment, or generalisation from this single DDoS scenario.

**Expected outcome:** a reproducible, human-reviewed experiment record that shows what SentinelAI did, what the model measured, what analysts reviewed, and what remains uncertain. A successful benchmark is evidence about this dataset and protocol—not proof of production network protection.


## Documentation map

- [User guide](docs/USER_GUIDE.md) — complete step-by-step journey through every application page, from account setup and CSV registration to alerts, investigations, reports and Billing.
- [Dataset sources and acquisition](docs/DATASET_SOURCES.md) — official CICIDS2017, TON_IoT and UNSW-NB15 publisher sources, download guidance, provenance, checksums and plan/payment clarification.
- [Research plan](docs/RESEARCH_PLAN.md) — research question, objectives, evaluation design and leakage controls.
- [Security and privacy](docs/SECURITY_AND_PRIVACY.md) — implemented controls, data-handling boundaries and outstanding operational verification.
- [Submission readiness](docs/SUBMISSION_READINESS.md) — evidence-backed release status, known limitations and remaining acceptance checks.

