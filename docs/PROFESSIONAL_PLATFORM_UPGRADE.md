# SentinelAI professional platform upgrade

This document tracks the implementation of the professional research and analyst capabilities requested for SentinelAI. It is deliberately status-based: a navigation label or design mock-up is not evidence that a backend workflow is implemented.

## Release principles

- Preserve the current Security Operations, Research & Evaluation, Governance and Account navigation structure.
- Build on persisted dataset, run, alert, investigation and audit records.
- Keep research approval human-reviewed.
- Never manufacture detection metrics, threat intelligence, alert activity or licence permissions.
- Keep the original uploaded dataset unchanged; preprocessing decisions belong to a versioned experiment.
- Treat the current product as a research and analyst decision-support environment, not a live packet sensor or automated blocking system.
- Ship changes through a feature branch, CI and review before production deployment.

## Work delivered in this branch

### Dataset quality evidence profile

The Dataset Research Audit page now adds:
- Observed class distribution from the uploaded CSV inspection record.
- A descriptive majority-to-minority class ratio where the counts permit calculation.
- Aggregated missing and infinite values from the numeric-column audit.
- An explicit statement that licence review is not independently verified by the application.
- Existing duplicate-row, repeated-feature, conflicting-label, feature-schema and destination-port evidence remains visible.

There is intentionally no single weighted "dataset quality score". Such a score would hide the research trade-offs and imply a validated weighting scheme that SentinelAI does not yet have.

### False-alert intelligence

A new False-alert analysis workspace is added. It reads only completed persisted experiment summaries and presents:
- Selected alert threshold.
- Validation false-positive rate.
- Held-out test false-positive rate.
- Benign test rows and false alerts.
- False alerts per 10,000 benign records.
- False alerts by predicted attack category when class labels and a confusion matrix are present.

The page warns that a validation FPR target is not a guarantee on an external test partition. Pooled counts are labelled descriptive and are not presented as a cross-dataset benchmark. Missing metrics remain unavailable.

### Reproducibility report export

The Research Reports page now exports a versioned JSON snapshot for each completed persisted run. Where the dataset record is available, each manifest includes its identifier, source, file name, SHA-256, dimensions, target column, approval state and stored validation report, alongside the run configuration, timestamps, model version and experiment summary. The export explicitly identifies itself as a portable snapshot rather than a signed or immutable attestation.

### Investigation timeline API

An append-only timeline is now backed by a dedicated database model and scoped API endpoint. Opening an investigation, changing its status or assignee, and adding an analyst note creates a timestamped event with an actor reference. Users can read only events for investigations they own unless they hold an administrator role. Timeline event update and delete methods are not exposed. The first release supports notes and workflow events; binary evidence attachments and private evidence retention remain separate work.

## Remaining implementation work

The following items are not represented as complete by this release and require separate code, schema, workflow and security validation.

### Research quality and scientific credibility

1. **Feature redundancy and leakage diagnostics — partially implemented**
   - The ML runner already records duplicate full-row/feature fingerprints, cross-split duplicate overlap, and optional group/timestamp overlap when those columns are explicitly supplied.
   - The default worker split groups identical model-feature fingerprints to avoid placing exact duplicate feature rows in separate partitions.
   - The streaming dataset audit now computes Pearson correlations for up to 100 numeric features using a deterministic reservoir sample (5,000 rows), surfaces pairs at |r| ≥ 0.995, and displays the sample, threshold and limitations in the Dataset Research Audit UI. No feature is automatically removed.
   - Remaining: categorical association, nonlinear relationships, automatic discovery of capture/session/time columns, and richer reviewer decisions for the complete split-leakage report. Findings remain advisory.

2. **Cross-dataset evaluation — first strict release implemented on the feature branch**
   - `POST /api/cross-dataset-evaluations/` queues a source/target dataset pair; `GET` lists the owner-scoped evaluation history.
   - `process_cross_dataset_evaluations` runs outside HTTP requests, verifies both private-file SHA-256 values, and stores the model artifact privately.
   - Queueing requires an active, unexpired Researcher subscription (administrators can bypass); authorised research roles can still read existing results.
   - The first release requires both datasets to be approved and owned by the same workspace, with exact column names/order, target-column name and reviewed class-label set. It deliberately performs no feature or label mapping.
   - Model fitting and threshold selection use only the source dataset; the target dataset remains an external test set. Results and limitations are stored separately from ordinary single-dataset runs.
   - Remaining: explicit, reviewer-authored feature/label mapping for compatible-but-different schemas, domain-shift summaries, and end-to-end execution verification on a deployed worker.

3. **Reproducibility manifest**
   - A Research Reports JSON export now bundles each completed run's stored configuration and summary with available dataset identity, SHA-256, provenance and validation report.
   - The export is a portable snapshot, not a signed or immutable attestation.
   - Still required: persist a run-time manifest at queue time with code commit, dependency versions, split/preprocessing policy and threshold settings; prevent mutation and verify the manifest on retrieval.

4. **Expanded false-positive analysis**
   - Preserve per-run and per-dataset results.
   - Add threshold curves and confidence intervals only when raw prediction scores and suitable sampling assumptions are available.
   - Avoid averaging unlike datasets or runs without a documented statistical protocol.

### Analyst workflows

5. **Threat-intelligence enrichment — first provider adapter implemented**
   - Adds a provider-neutral record model and an opt-in VirusTotal adapter for public IPv4, domain, URL and file-hash indicators.
   - Uses a fixed HTTPS provider host, validated indicator formats, a 12-second request timeout and a dedicated 10-requests-per-minute authenticated-user throttle.
   - Persists provider, source URL, retrieval time, 24-hour expiry, indicator type, derived provider-analysis ratio and a bounded summary of provider statistics.
   - Missing VIRUSTOTAL_API_KEY returns an explicit configuration error; it never fabricates a result. Provider HTTP 429 and upstream failures are surfaced.
   - Remaining: configure the provider key, verify live sandbox/provider behaviour and terms, add a second provider, scheduled refresh/expiry handling, and incident-to-indicator correlation. No private IP ranges are queried.

6. **Investigation timeline and evidence — partially implemented**
   - The existing investigation timeline records creation, notes, status changes and assignment changes.
   - Separate case evidence is now stored through the private Django storage backend, with owner-scoped upload/download, file size/type/signature checks, SHA-256, audit events and append-only evidence records.
   - Remaining: evidence attachments directly on legacy single-alert investigations, a formal retention/deletion policy, malware scanning and deployed private-storage recovery/download tests.

7. **Case management — first release implemented on the feature branch**
   - Adds a case reference, title, description, priority, status, outcome, assignment, resolution notes and a many-to-many relationship to alerts.
   - Adds append-only case timeline events for creation, notes, status/assignment changes and evidence additions.
   - Adds owner-scoped APIs and a Cases workspace for creating cases, linking alerts, changing status, adding notes and uploading/downloading private evidence.
   - Evidence is not served through public media URLs. The API does not expose evidence update/delete methods.
   - Remaining: full outcome/resolution workflow controls in the UI, assignment administration UX, malware scanning, retention administration and two-account deployed storage verification.

8. **Advanced explainability**
   - Compare local SHAP explanations with global feature importance using the same model and documented evaluation sample.
   - Show explanation method, sample size, model version and limitations.
   - Do not describe feature contributions as causal explanations.

### Professional platform capabilities

9. **Research projects — initial API and UI implemented**
   - Adds personal or workspace-linked project records, project membership roles and owner/manager permissions.
   - Adds a Research Projects UI for creating and listing projects.
   - Project and workspace records are owner/member scoped; viewer membership is read-only for project creation.
   - Remaining: link existing datasets, runs, reports, cases and evidence to projects, and prove all related object access is tenant-scoped before moving existing records.

10. **Institutional workspaces — initial API and UI implemented**
    - Adds workspace ownership and explicit owner/admin/analyst/researcher/viewer membership roles.
    - Owners/admins can add active existing accounts as members; membership changes are audit logged.
    - Workspace lists and project visibility are membership-scoped. Workspace deletion is blocked while projects remain. Project membership uses the explicit `ProjectMembership` join model; no redundant many-to-many field is exposed.
    - Workspace/project creation and provider enrichment require the active Researcher entitlement; administrators can bypass.
    - Remaining: invitation and email verification flows, member removal/role-change UX, institution-level billing, tenant-scoped datasets/runs/cases/evidence, and independent two-tenant penetration testing.

11. **Professional reports**
    - Include provenance, licence status, audit findings, methodology, split strategy, metrics, confusion matrices, thresholds, SHAP method, limitations and reproducibility manifest.
    - Include source links and distinguish production workspace runs from repository CI benchmarks.

12. **Notifications — in-app first release implemented**
    - Adds persisted owner-scoped notifications with read/unread state.
    - Current triggers cover case creation/status/evidence, cross-dataset queue/completion/failure, session revocation and verified subscription activation.
    - The Notifications workspace lists and marks the authenticated user's notifications as read/unread.
    - Remaining: dataset upload/approval and investigation event triggers, retention controls, email delivery, verified sender configuration and retry handling.

13. **Account security — partially implemented**
    - Login throttling and password reset are already present.
    - Adds authenticated session listing and per-session revocation, using SHA-256 session references rather than exposing raw session keys. Revocation is owner-scoped and audit-logged.
    - Remaining: verify email ownership before enabling account recovery, record richer login/device security events, administrator role-change audit, and add notification-based suspicious-login alerts.
    - Preserve the existing least-privilege Research Evaluator default.

### Production readiness

- Test upload -> private storage -> inspection -> human approval -> worker -> metrics/artifacts -> alerts -> investigation -> report export.
- Test two-user isolation for every object and every nested file/download endpoint.
- Test background worker retry, idempotency and failure recovery.
- Test private object retention and full file recovery, not only database backup/restore.
- Complete M-Pesa sandbox callback and subscription activation tests before enabling paid entitlements.
- Backend paid gates now cover cross-dataset evaluation, research project/workspace mutations and threat-intelligence enrichment; free/expired accounts are denied and administrators can bypass. This is not yet a complete feature/usage quota matrix or institutional billing tier.
- Complete M-Pesa callback, idempotency, receipt, renewal and expiry acceptance tests before treating payment activation as production-ready.
- Complete independent security and usability reviews before accepting institutional or sensitive production data.

## Acceptance criteria

A capability is complete only when:
1. Its persisted data model and API are implemented where required.
2. Object-level permissions and negative tests are in place.
3. The user interface is connected to real API data and has meaningful empty/error states.
4. Automated tests and production build pass.
5. Documentation states limitations and operational configuration.
6. A deployed end-to-end test confirms the workflow.

## Current release boundary

This branch now includes a strict source/target cross-dataset evaluation workflow, measured leakage reporting already present in the ML runner, multi-alert case management, case timelines and owner-scoped private evidence upload/download. These features have passed or are awaiting CI verification at the current branch head; they have not yet passed a fresh deployed-preview or two-account production-storage acceptance test. Institutional tenancy, provider-backed threat intelligence, categorical/nonlinear leakage diagnostics, full subscription plan/feature/usage entitlement matrix, formal evidence retention, email verification and richer account-security monitoring remain outstanding. A paid Researcher gate is implemented for cross-dataset evaluation only. Basic in-app notifications are implemented; email delivery and broader event coverage are not. Basic session listing/revocation is implemented but still requires deployed multi-account verification.


## Project-linked collaboration and case workflow hardening

- Dataset records and security cases can now be linked to a research project. Dataset registration (both direct upload and private Blob finalization) validates project membership before associating the data.
- Project owners, managers, analysts and researchers can attach datasets and cases. Project/workspace members can discover linked datasets, runs, alerts, investigations, cases, timelines and evidence within their project; write operations require the appropriate project role.
- Cross-dataset evaluation and model runs validate that the requester owns the datasets or has write access through their research project.
- Case status, outcome, resolution, assignment, notes and evidence additions are recorded in the append-only case timeline. Assigned analysts can access their cases and append notes/evidence.
- Workspace/project and threat-intelligence reads are separated from paid mutations. Researcher entitlement is checked server-side for creation and modification actions; cross-dataset evaluation creation remains entitlement-gated.
- Browser sessions now default to a 12-hour lifetime and expire on browser close; password-reset tokens default to a 30-minute lifetime. These values can be overridden by server environment settings.

These additions are covered by project isolation, role, case assignment and timeline tests. Current-head GitHub Actions run #608 passed all four jobs, including 86 Django tests, React production build, ML validation, dependency audit, Bandit scan, migration-state check and migration application. The deployed two-account acceptance test remains outstanding.


## Private evidence malware scanning and retention

- Evidence attachments now persist a malware-scan state: `pending`, `clean`, `infected` or `error`. Downloads are served only after a successful ClamAV `INSTREAM` scan returns `OK`; infected, pending and failed scans are fail-closed and cannot be downloaded.
- Configure `EVIDENCE_CLAMAV_HOST` and optionally `EVIDENCE_CLAMAV_PORT` (default `3310`) and `EVIDENCE_CLAMAV_TIMEOUT_SECONDS` (default `8`) to point to a trusted, private ClamAV daemon. Do not expose unauthenticated clamd TCP publicly. If no scanner is configured, uploaded evidence remains quarantined; it is not silently treated as safe.
- Retry pending or failed scans using `python manage.py scan_pending_evidence --limit 100`. Run this as a scheduled/worker task after the private scanner is available.
- Evidence records now support an explicit retention date, legal hold and purge timestamp. Administrators can manage the retention date and legal hold in Django Admin. No default expiry date is invented or applied to existing evidence.
- `python manage.py purge_expired_evidence` is dry-run only. Review its output, then use `python manage.py purge_expired_evidence --execute` to delete expired files that are not on legal hold. File hash, filename, size, case linkage and purge timestamp remain in the database and an audit event records the purge.
- This is a retention control, not a legal compliance certification. The organization must define and approve retention periods, legal-hold procedures, backups and deletion obligations before production use.
