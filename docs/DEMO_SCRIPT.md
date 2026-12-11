# SentinelAI competition demonstration

**Target duration:** 4–5 minutes  
**Audience:** competition judges, cybersecurity reviewers and research evaluators  
**Environment:** production deployment with an authorised analyst account; use the repository's labelled synthetic demonstration CSV unless a licensed, approved research dataset is available.



## Release identity — 11 December 2026

- Public production URL: https://sentinelai-naom6083-2980.vercel.app — READY on `main` commit `a0db69a028bc677b3955d60970d94f6564683722`.
- Last confirmed READY PR #9 preview: https://sentinelai-platform-preview-5n2xug1za-naom6083-2980.vercel.app — READY on commit `774ba835e5b7ea192ca0c487df0dcb3ccd038903`; preview SSO remains enabled.
- The current PR #9 head is `774f2bc31297cc0bdea0da14237c58e524c85a6f`. It contains documentation-only changes after the last confirmed READY preview and has no matching Vercel deployment record or GitHub Actions run in the checked history. Verify a READY deployment for the exact latest SHA before presenting that version.
- PR #9 is open, unmerged and currently not mergeable; its branch is substantially diverged from `main`. Do not present PR #9-only capabilities as part of public production.
- The previously shared URL `https://sentinelai-878qe681p-naom6083-2980.vercel.app` points to a different, older preview commit on `feature/overview-operational-insights`. It is not the current production or PR #9 release.

For a public judging session, use the public production URL and demonstrate only features confirmed on that deployment. Use the protected PR #9 preview for authorised internal acceptance. Vercel READY status confirms a deployment build, not a completed authenticated browser workflow.

## Before presenting

- Confirm the production URL opens in a private/incognito browser without Vercel team authentication.
- Use a controlled demo account. Public registration creates a Research Evaluator account with read-only permissions; an administrator must grant an analyst role for upload and investigation demonstrations.
- Confirm the analyst session, private-file upload and API are working.
- If demonstrating dataset approval, have a separate authorised administrator account available. Do not bypass the approval gate.
- Use `research/datasets/demo/sentinelai_synthetic_flows.csv` for software workflow demonstration only. Its data are synthetic; do not present its model scores as research findings.
- Do not show real network identifiers, credentials, personal data, database URLs, Blob tokens or password-reset tokens.
- If the SMTP sender is not configured, do not demonstrate password-reset email delivery as a working production feature.

## 0:00–0:40 — The problem and the product

**Say:**

"SentinelAI is an explainable, dataset-driven network intrusion-detection research platform. It helps security researchers inspect labelled network-flow data, evaluate machine-learning models, review suspicious records and understand which model features influenced a prediction. The platform keeps research evidence and analyst decisions connected through an auditable workflow."

"SentinelAI is not a live packet sensor, firewall or automated blocking system. It analyses authorised datasets and keeps human analysts responsible for investigation decisions."

## 0:40–1:20 — Secure research workspace

1. Open the production URL.
2. Sign in with the authorised analyst demo account.
3. Show the workspace overview and the dataset, detection-run, alert, investigation and audit areas.
4. Explain that new public registrations receive the least-privileged Research Evaluator role; analyst and administrator permissions require explicit approval.

**Say:**

"Access is enforced by the backend, not just by hiding interface controls. Ordinary users see only their own workspace records, while approval and privileged administration are restricted."

## 1:20–2:10 — Dataset intake and provenance

1. Open the dataset area.
2. Upload `research/datasets/demo/sentinelai_synthetic_flows.csv`.
3. Show the detected schema, target column, row/feature counts, validation status and checksum.
4. Open **Dataset Research Audit** under AI RESEARCH LAB. Show the production CICIDS2017 audit: 2,633 exact duplicate rows, the exact duplicate `Fwd Header Length.1` column, 34 infinite values in each of `Flow Bytes/s` and `Flow Packets/s`, and the strong `Destination Port`/label association.
5. State explicitly that this dataset remains **validated, not research-approved**. The audit is evidence for human review; it did not remove features or train a model.
6. Show provenance and licensing fields. Use the labelled synthetic CSV for the model-run demonstration unless a separately authorised and approved research dataset is available.

**Say:**

"Every dataset is treated as untrusted input. SentinelAI validates its structure, records a checksum and provenance, and runs a separate research audit for duplicate rows, duplicate feature vectors, label conflicts, non-finite values and suspicious feature distributions. Our CICIDS2017 intake audit found a duplicate header and strong destination-port association, so that dataset remains unapproved pending documented review. Passing structural checks is not the same as research approval."

## 2:10–2:50 — Approval and model run

1. Switch to the authorised administrator account.
2. Review validation results and feature/leakage notes.
3. Approve the synthetic dataset only for the demonstration.
4. Return to the analyst account.
5. Queue the documented baseline run and show its queued/processing/completed status.
6. If a worker is not available during the live session, use the pre-recorded successful CI evidence and say so. Never fabricate a completed run.

**Say:**

"Training and evaluation are handled by a bounded background worker rather than running inside the web request. The run records its configuration and provenance so the evaluation can be reviewed later."

## 2:50–3:40 — Alerts and explainability

1. Open the completed run and show the persisted evaluation summary.
2. Open an alert and its explanation.
3. Point out the predicted label, confidence/score, severity heuristic and top contributing features.
4. Explain that SHAP describes model behaviour, not causality, and that an uncalibrated score is not a probability.
5. Start or update an investigation using the analyst account.

**Say:**

"An alert is a model-generated lead, not proof of an incident. Explanations help an analyst understand what influenced the model, while the investigation record captures the human review."

## 3:40–4:20 — Audit and recovery

1. Show the audit history for dataset, run or alert changes.
2. Mention the verified encrypted PostgreSQL backup and isolated restore.
3. Mention the private Blob recovery canary: encrypted synthetic object backup, restore to a separate private object path, SHA-256 verification and cleanup.
4. State clearly that the canary proves the recovery mechanism, not a full inventory backup of all user files.

## 4:20–5:00 — Research evidence and limitations

**Say:**

"We evaluated the pipeline on two public benchmark sources: a specific CICIDS2017 Friday DDoS subset and the official UNSW-NB15 partitions. These are controlled offline experiments, not live network trials. The UNSW external-test false-positive rate was materially higher than the validation target, which is why SentinelAI exposes limitations rather than presenting a single headline accuracy."

"Current priorities are independent capture/session/time leakage review, broader attack coverage, calibrated risk scores, production email verification and further external validation."

## Judge questions — concise answers

**Does SentinelAI monitor a live network?**  
No. It evaluates authorised, labelled network-flow datasets. Live packet capture and automated response are outside the current scope.

**Does a high model score prove malicious activity?**  
No. A model score is a triage signal. SHAP explains model behaviour, not causality, and analysts must validate findings.

**What did the production dataset audit find?**  
The CICIDS2017 Friday-afternoon DDoS file had 2,633 exact duplicate rows, an exact duplicate Fwd Header Length.1 feature, 34 infinite values in each of two rate columns, and a strong destination-port/label association. The audit found no feature-identical conflicting-label groups. The dataset remains unapproved until an authorised reviewer documents feature handling and split strategy.

**How do you address data leakage?**  
The intake process records schema findings and requires explicit feature decisions and administrator review. Current fingerprint-based duplicate controls are limited; capture-, host-, session- and temporal independence still require further validation.

**How is data protected?**  
The application uses server-side role permissions, owner-scoped records, CSRF-protected sessions, bounded CSV validation and private Blob storage. Encrypted PostgreSQL backup and isolated restore have passed. The private Blob canary recovery has passed, but a full inventory-backed object recovery test remains outstanding.

**What is the most important benchmark limitation?**  
CICIDS2017 evidence covers one DDoS scenario. UNSW-NB15 produced a 4.473% benign false-positive rate on the official test partition at the selected threshold. Neither benchmark proves effectiveness on current live networks.

## Submission evidence checklist

- [ ] Production URL loads in a private browser without Vercel team authentication.
- [ ] The demo analyst and administrator accounts are authorised and work.
- [ ] The Dataset Research Audit screenshot shows the real production findings and clearly retains the unapproved status.
- [ ] One complete dataset lifecycle has been executed and captured on the actual deployed application.
- [ ] Screenshots are genuine, current and contain no secrets or personal network data.
- [ ] Synthetic data are labelled as synthetic in every slide/screenshot.
- [ ] Benchmark metrics are copied from the run artifacts and are not conflated with the synthetic demo.
- [ ] Dataset sources, licences and citations are included in the submission.
- [ ] Limitations and future work are stated clearly.
