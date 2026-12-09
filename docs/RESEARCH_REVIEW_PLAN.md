# CICIDS2017 research review and leakage-evaluation plan

**Dataset under review:** CICIDS2017 — Friday Afternoon DDoS  
**Registered production state:** `validated` (not approved)  
**Current registered file:** 225,745 rows; 78 features; target `Label`  
**Research audit:** version 2, completed 9 December 2026  
**Purpose:** define a reproducible, leakage-aware evaluation before any further training.

## 1. Approval and provenance gate

Do not queue or train on the registered production dataset until an authorised administrator/reviewer has:

1. reviewed the complete intake and research-audit report;
2. documented the feature decision, duplicate-row handling, non-finite-value policy and split strategy in dataset notes;
3. confirmed the dataset's source, acquisition path, exact mirror repository/revision, file checksum and any transformations;
4. confirmed the intended use is permitted by the source terms; and
5. recorded the approval or rejection decision through the existing administrator-only workflow.

The official Canadian Institute for Cybersecurity / University of New Brunswick page says CICIDS2017 is publicly available for researchers and requests citation of the 2018 dataset paper. The page does not specify an SPDX licence or explicitly grant commercial-use or redistribution rights. This is not sufficient evidence for a blanket commercial-use or redistribution claim. Official source: https://www.unb.ca/cic/datasets/ids-2017.html. Paper DOI: https://doi.org/10.5220/0006639801080116.

The registered copy came through a third-party Hugging Face mirror. Pin the exact repository and commit/revision, preserve the download URL and retrieval date, and compare the file hash against an official-source download where possible. If byte-level hashes differ, document the mirror's transformations and do not claim byte-identical provenance. Do not redistribute the file pending confirmation of the applicable terms.

## 2. Confirmed intake findings

| Finding | Result | Required treatment |
|---|---:|---|
| Rows examined | 225,745 | Preserve source count |
| Exact duplicate full rows | 2,633 | Investigate and record deterministic deduplication policy before splitting |
| Repeated feature vectors excluding target | 2,633 | No conflicting labels were detected; still prevent duplicate vectors crossing train/test |
| Conflicting-label duplicate rows / groups | 0 / 0 | Record as an audit result, not proof of label correctness |
| `Fwd Header Length.1` equals `Fwd Header Length` | 225,745 / 225,745 | Exclude the redundant suffixed feature in the primary analysis; preserve raw source and audit evidence |
| Missing numeric values | 0 | Retain this observation |
| Infinite `Flow Bytes/s` values | 34 | Convert non-finite values to missing, then fit imputation on training folds only |
| Infinite `Flow Packets/s` values | 34 | Same training-only preprocessing rule |
| Destination ports | 23,950 distinct | Investigate scenario association; do not infer leakage from association alone |
| Port 80 labels | 128,024 DDoS; 8,927 BENIGN | Include a no-port ablation |
| Most frequent ports 53 and 443 | BENIGN only | Treat as an additional scenario-structure warning |

No automatic feature removal, data approval or model training was performed by the intake audit.

## 3. Preprocessing protocol

Create a new, immutable experiment dataset/version; never overwrite the uploaded source.

1. Verify the raw SHA-256 before any transformation.
2. Preserve the original row order and source row number in a separate provenance manifest.
3. Remove the redundant `Fwd Header Length.1` column from the primary feature matrix only after retaining its equality result in the experiment record.
4. Decide whether to retain all repeated observations or deduplicate exact full rows. Run a documented sensitivity comparison if both policies are scientifically defensible. Never deduplicate using labels as a feature.
5. Convert positive/negative infinity to missing values using a deterministic preprocessing step. Fit imputers/scalers/encoders only on each training fold; apply the fitted transforms to validation/test data.
6. Keep `Label` exclusively as the target. Exclude timestamps, IP addresses, flow identifiers and any other identifiers from model features unless a separate, justified experiment explicitly tests them.
7. Save the exact feature list, preprocessing configuration, source checksum, code commit, random seeds and row counts for every split.

## 4. Split design and leakage controls

The current CSV is a Friday-afternoon DDoS subset. Its CSV does not provide a complete five-tuple suitable for definitive flow/session reconstruction. Random stratified splitting alone is not adequate evidence of independence.

Required primary evaluation:

- Prefer rebuilding flow features from the original PCAPs while retaining source capture, time window, host and flow/session metadata in a separate grouping manifest.
- Keep every duplicate/near-identical flow group, session and source capture wholly within one partition.
- Use chronological holdout where reliable timestamps exist; train on earlier time windows and evaluate on later, non-overlapping windows.
- Where the source design has only one DDoS capture/scenario, state that limitation plainly. A split within one capture cannot establish cross-capture generalisation.
- Do not use the target label or test outcomes to define feature transformations, deduplication thresholds, feature selection or model tuning.
- Keep a final holdout untouched until model and threshold choices are frozen on training/validation data.

If original capture/session metadata cannot be recovered, do not describe the result as capture- or session-independent. Use the strongest available grouped split, label its limitations, and prioritise an additional dataset with independent capture conditions.

## 5. Required ablation matrix

Run all variants with identical row partitions, seeds, model family, tuning budget and threshold-selection rules. Change only the listed factor.

| Experiment | Features | Question |
|---|---|---|
| A — baseline | All otherwise-valid features, excluding exact duplicate header | Reference performance |
| B — no destination port | Baseline minus `Destination Port` | Does performance depend strongly on port/scenario association? |
| C — no port or address-like identifiers | Baseline minus destination port and any address/identifier fields | How much does performance rely on environment identifiers? |
| D — duplicate-row sensitivity | A repeated-row-preserving vs documented deduplicated cohort | Are results inflated by repeated observations? |
| E — grouped/time holdout | Same feature set under strongest capture/session/time-aware split | Does performance generalise beyond correlated rows? |

Report per-class precision, recall and F1; macro-F1; confusion matrix; false-positive rate on benign traffic; precision-recall AUC; calibration where applicable; confidence intervals across repeated seeds; and exact class counts per partition. Include the threshold selection rule and show both validation and untouched test results. Do not report only accuracy or a single headline score.

## 6. Interpretation rules

- A large drop in B relative to A is evidence that destination port materially contributes to the benchmark result; it is not by itself proof of leakage.
- A large drop from random/grouped evaluation to time/capture holdout is evidence that the original split overstated generalisation.
- If a valid independent capture holdout cannot be formed from this subset, state that the experiment cannot establish cross-capture generalisation.
- A low false-positive rate on one benchmark does not establish a low operational false-positive rate.
- SHAP describes model behaviour on the evaluated data; it does not establish causal influence.
- Keep all benchmark claims scoped to the exact dataset version, scenario, split, model, threshold and seed set.

## 7. Evidence to attach before approval

- [ ] Original-source URL, mirror repository/revision, retrieval timestamp and SHA-256.
- [ ] Written provenance/terms decision, including any commercial-use or redistribution restrictions.
- [ ] Duplicate-row policy and row-count reconciliation.
- [ ] Redundant-header exclusion record.
- [ ] Non-finite-value preprocessing configuration showing training-only fit.
- [ ] Feature allowlist and rationale for each identifier-like feature.
- [ ] Split manifest with capture/session/time grouping evidence.
- [ ] A/B/C/D/E result tables and per-class metrics.
- [ ] Repeated-seed variability and threshold-selection record.
- [ ] Reviewer rationale entered in dataset notes and formal administrator approval/rejection.

**Current decision:** research review required. The dataset remains `validated`, not `approved`. This plan authorises no training and does not change any production record.
