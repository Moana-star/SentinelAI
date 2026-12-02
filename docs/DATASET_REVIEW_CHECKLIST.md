# SentinelAI dataset research-approval checklist

Use this checklist before an authorised administrator changes a dataset from **Basic checks passed** to **Research review approved** in Django admin.

A basic upload validation result is not evidence that a dataset is suitable for unbiased research evaluation. Approval should be based on documented review, not the status label alone.

## Provenance

- [ ] Official or otherwise authoritative source URL recorded.
- [ ] Access date, archive/file name and dataset citation recorded.
- [ ] SHA-256 checksum matches the preserved source file.
- [ ] Dataset licence/terms checked for the intended academic use.
- [ ] Any extraction, filtering, merging, sampling or row removal documented.
- [ ] Original source file preserved unchanged and excluded from Git.

## Target and schema

- [ ] Target column and label meanings checked against dataset documentation.
- [ ] Class distribution reviewed, including rare classes and missing labels.
- [ ] Feature names and definitions reviewed.
- [ ] Identifier-like fields (flow/record/session IDs, IP addresses) reviewed.
- [ ] Timestamps and capture/session fields reviewed for temporal or scenario leakage.
- [ ] Label proxies and post-event/target-derived fields reviewed.
- [ ] Numeric/categorical types, missing values, infinities and constant columns reviewed.
- [ ] Feature inclusion/exclusion decisions documented with reasons.

## Duplicate and split integrity

- [ ] Exact duplicate rows/flows measured.
- [ ] Duplicate or near-duplicate flows across proposed splits investigated.
- [ ] Capture, host, session or scenario grouping considered.
- [ ] Time ordering and attack scheduling considered.
- [ ] Split strategy justified (row-stratified, grouped or temporal) for this dataset.
- [ ] Preprocessing fit only on training data.
- [ ] Resampling applied only to training data.
- [ ] Threshold/model selection restricted to validation data.
- [ ] Final test set kept untouched until final evaluation.

## Approval record

Record the reviewer, review date, protocol version and a concise explanation in the dataset's admin notes. If any high-risk issue is unresolved, leave the status at **Basic checks passed** or **Pending review**; do not mark the dataset research-approved.

Research approval is a workflow gate, not proof of perfect data or a guarantee of generalisation. Revisit approval if the source file, target definition, feature set or split protocol changes.
