# CICIDS2017 Friday DDoS — exploratory benchmark record

**Run:** `6ff1580f5f81-20261207T114927375337Z`  
**Date:** 2026-12-07  
**Status:** Recorded experiment; not independently audited and not a production-performance claim.

## Dataset provenance

- Official dataset page: https://www.unb.ca/cic/datasets/ids-2017.html
- Selected file: `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`
- Scope: one Friday afternoon DDoS flow CSV, not the complete CICIDS2017 collection.
- Mirror: `c01dsnap/CIC-IDS2017@ab9327e`
- Size: 77,123,859 bytes
- SHA-256: `6ff1580f5f81c0ae28a26f7631721018577f5f7c5e0feac28b795fcfe7b411ee`
- Rows: 225,745
- Labels: BENIGN 97,718; DDoS 128,027
- The original CSV was preserved unchanged.

## Feature review

- `Destination Port`: excluded from the primary model because it may encode the service distribution of this single DDoS scenario. Preserve it for a future sensitivity analysis.
- `Fwd Header Length.1`: excluded because the source file repeats the `Fwd Header Length` header and direct comparison showed the two columns were exactly equal across all 225,745 rows.
- The two exclusions are documented decisions, not silent automatic feature removal.

## Evaluation protocol

- Model selection: XGBoost selected using validation macro-F1.
- Random seed: 42.
- Split: 70% train, 15% validation, 15% held-out test.
- Split method: two-stage group shuffle using fingerprints of the retained model-feature vectors.
- Rows: train 158,051; validation 33,806; test 33,888.
- Test labels: BENIGN 14,757; DDoS 19,131.
- Identical feature groups spanning splits: **0**.
- The audit found 2,007 repeated feature groups (4,455 repeated rows after the first occurrence); these were kept within one split. The audit remains marked for review because repeated feature vectors may reflect legitimate repeated behaviour or collection artefacts.

## Held-out results

| Metric | Result |
|---|---:|
| Accuracy | 99.9882% |
| Macro precision | 99.9888% |
| Macro recall | 99.9872% |
| Macro F1 | 99.9880% |
| ROC-AUC (OvR macro) | 99.999997% |
| PR-AUC (macro) | 99.999998% |
| Benign false-positive rate (argmax predictions) | 0.0203% |
| False alerts per 10,000 benign records (argmax predictions) | 2.03 |

Confusion matrix (actual rows; predicted columns; class order BENIGN, DDoS):

|  | Predicted BENIGN | Predicted DDoS |
|---|---:|---:|
| Actual BENIGN | 14,754 | 3 |
| Actual DDoS | 1 | 19,130 |

The validation-selected binary alert threshold was 0.612656. At that threshold, the held-out binary alert analysis recorded 1 false alert among 14,757 benign records (0.0068% FPR; 0.68 per 10,000 benign records). Threshold-specific alert metrics are reported separately from the argmax confusion matrix.

## Explainability and runtime

- SHAP method: PermutationExplainer.
- Held-out rows explained: 25.
- Highest global mean absolute SHAP features: Fwd Packet Length Max, Init_Win_bytes_forward, Total Length of Fwd Packets, Fwd Packets/s, and Fwd Packet Length Mean.
- Test prediction time: 0.0613 seconds for 33,888 rows.
- Measured throughput: approximately 552,442 rows/second in this CI environment.
- Process peak RSS: approximately 1,221.7 MB. This is the process high-water mark, not an isolated per-model memory measurement.
- Model SHA-256: `553c9391a063d06d3c39d0c6f1bfe2585332ea110675e625a20275ebdf357066`.

## Interpretation limits

1. This is a single DDoS scenario from one benchmark collection, not a multi-attack or live-network evaluation.
2. Feature-fingerprint grouping prevents identical retained feature vectors from crossing splits, but does not prove capture-, session-, host-, or time-level independence.
3. The unusually high scores must be interpreted in light of the dataset's scenario structure and should not be generalized to other traffic.
4. The dataset-specific repeated-feature audit remains marked for human review.
5. SHAP values describe this fitted model's behaviour; they are not causal evidence or proof that a flow is malicious.
6. The model is a research artifact and must not be used as a standalone security control.

## Reproduction

The pinned acquisition and experiment workflow is `.github/workflows/cicids2017-research.yml`. It downloads the source file, verifies its SHA-256, runs inspection and the reviewed experiment, and stores the model and complete run manifest as a short-lived GitHub Actions artifact. The raw dataset is not committed to this repository.
