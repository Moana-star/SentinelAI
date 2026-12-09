# CICIDS2017 Friday Afternoon DDoS — rerun record

**Run date:** 7 December 2026  
**Workflow:** GitHub Actions, CICIDS2017 benchmark acquisition and experiment, run #43  
**Code revision:** `2338ad1f695302113add7c85fc541f1224592c54`  
**Run ID:** `6ff1580f-20261207T115836554658Z`  
**Status:** Completed exploratory run; not independently audited.

## Dataset provenance

- Publisher: Canadian Institute for Cybersecurity, University of New Brunswick.
- Official dataset page: https://www.unb.ca/cic/datasets/ids-2017.html
- Selected file: `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`
- Pinned transport mirror: `c01dsnap/CIC-IDS2017@ab9327e`
- File size: 77,123,859 bytes.
- SHA-256: `6ff1580f5f81c0ae28a26f7631721018577f5f7c5e0feac28b795fcfe7b411ee`
- Rows: 225,745; columns: 79.
- Labels: BENIGN 97,718; DDoS 128,027.
- Missing target labels: 0; numeric infinite values: 64.
- Repeated source header: `Fwd Header Length`.

The mirror revision is pinned. The SHA-256 verifies the downloaded bytes against that mirror artifact; it is not a separately signed checksum from UNB. The official UNB page describes CICIDS2017 as publicly available for researchers and requests citation of the associated paper. It does not expressly set out commercial-use or redistribution rights; do not claim those rights without written clarification from CIC/UNB.

## Feature review

- `Fwd Header Length.1` is the repeated source column. Direct comparison found it identical to `Fwd Header Length` across all 225,745 rows; the duplicate is excluded from the primary model while the original source CSV is preserved.
- `Destination Port` is excluded from the primary model because it may encode scenario-specific endpoint/service context.
- Infinite values are handled within the training-fitted preprocessing pipeline.

## Evaluation protocol

- Candidates: Logistic Regression, Decision Tree, Random Forest and XGBoost.
- Selected model: XGBoost, chosen using validation macro-F1.
- Random seed: 42.
- Split: two-stage group shuffle using identical retained model-feature fingerprints.
- Train: 158,051; validation: 33,806; held-out test: 33,888.
- Identical feature groups spanning splits: 0.
- Repeated feature groups: 2,007 groups (4,455 repeated rows after the first occurrence), kept within one split and flagged for review.
- Validation threshold: 0.6126564741, selected to maximise attack recall subject to a benign false-positive-rate cap of 1%.
- SHAP: PermutationExplainer on 25 held-out records.

## Held-out results

At the validation-selected binary alert threshold:

| Metric | Result |
|---|---:|
| Attack precision | 0.999948 |
| Attack recall | 0.999948 |
| Attack F1 | 0.999948 |
| Benign false alerts | 1 of 14,757 |
| Benign false-positive rate | 0.00678% |
| False alerts per 10,000 benign records | 0.68 |

The recorded standard test summary reports accuracy 0.999882 and macro-F1 0.999880. Its argmax confusion matrix is TN 14,754, FP 3, FN 1, TP 19,130. Keep these default/argmax summary values distinct from the validation-threshold-specific binary alert metrics.

Observed throughput was approximately 584,940 rows/second; process peak RSS was approximately 1,223 MB. These are single-run CI observations, not controlled deployment benchmarks.

## Explainability

The 25-record SHAP sample's highest global mean absolute contributions included `Fwd Packet Length Max`, `Init_Win_bytes_forward`, `Total Length of Fwd Packets`, `Fwd Packets/s` and `Flow IAT Max`. SHAP describes model behaviour; it does not establish causation or prove malicious activity.

## Limitations

- This is one Friday-afternoon DDoS scenario, not the full CICIDS2017 collection or all attack categories.
- Feature-fingerprint grouping does not establish capture-, session-, host- or time-level independence.
- Repeated-feature patterns remain flagged for human review.
- The unusually high scores may reflect this dataset's scenario and collection structure. Do not generalise them to other attack types or live networks.
- This CI experiment is not production workspace dataset registration, production worker validation, or live network monitoring.
- The run has not been independently replicated or audited.

**Supported statement:** SentinelAI completed a reproducible exploratory binary classification run on a checksum-pinned CICIDS2017 Friday DDoS subset and generated bounded SHAP explanations.

**Unsupported statements:** guaranteed detection, live-network effectiveness, cross-attack generalisation, or verified real-world false-alert reduction.
