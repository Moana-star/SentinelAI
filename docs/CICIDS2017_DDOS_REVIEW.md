# CICIDS2017 DDoS file — pre-training review

**Artifact:** `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`  
**Inspection SHA-256:** `6ff1580f5f81c0ae28a26f7631721018577f5f7c5e0feac28b795fcfe7b411ee`  
**Inspection result:** 225,745 rows, 79 parsed columns, target `Label`.

## Findings from the recorded inspection

- Class counts: 97,718 `BENIGN`; 128,027 `DDoS`.
- No missing target labels.
- Four missing values in `Flow Bytes/s`.
- 64 infinite numeric values were detected.
- The source repeats the `Fwd Header Length` column header; pandas exposes the second occurrence as `Fwd Header Length.1`.
- `Destination Port` is flagged for review because it may encode scenario or capture context.
- `Fwd Header Length.1` is flagged as a duplicate-source-column measurement.
- The inspection marked the file as requiring feature cleaning/review. Inspection does not modify the original CSV.

## Training is intentionally gated

No experiment was run for this file. The automated workflow only downloads and inspects the source. Training requires a deliberate reviewer dispatch with:

1. A documented keep/exclude decision and rationale for `Destination Port`.
2. A documented keep/exclude decision and rationale for `Fwd Header Length.1`.
3. Verification of dataset provenance and applicable usage terms.
4. A reproducible cleaning policy for non-finite values and duplicate-column handling.
5. A reviewed split design that considers capture/time grouping and possible scenario leakage.

Do not invent feature decisions merely to make the workflow pass. The original downloaded CSV should remain immutable; any cleaned derivative should have its own checksum, transformation record and provenance.

**Status:** Downloaded and inspected; not approved for model training.
