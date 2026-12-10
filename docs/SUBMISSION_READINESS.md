# SentinelAI submission readiness

**Verification date:** 10 December 2026  
**Repository:** `Moana-star/SentinelAI`  
**Production branch:** `main`  
**Repository state:** current changes are tracked on the `main` branch; see the repository commit history for the exact revision.  
**Latest verified Vercel Production application commit:** `1d819336e6eaa3aad372019b48a07187dba4a836`



## Repository and deployment update — 10 December 2026

- Current `main` HEAD: `cbfa936229f37141d5aadceb4e7b080840f0c0b1` (telemetry JSON field aligned with the initial migration).
- Latest full CI run for that commit: [run 48561140777](https://github.com/Moana-star/SentinelAI/actions/runs/48561140777) — backend security/dependency checks, Django API tests, ML data-validation tests, and React production build all passed.
- The existing Vercel Production deployment is behind the current `main` commit. The deployment attempt for the latest revision was rejected because the account had exceeded its daily deployment quota. Do not claim that the latest sensor-ingestion changes are deployed until a new READY production deployment is verified against the intended commit.
- The repository now includes a registered-sensor Suricata flow-ingestion endpoint and forwarder. This integration stores and deduplicates authorised flow events; it does not perform streaming model inference, produce live threat verdicts, or block traffic.
- Repository presentation was refreshed with a rewritten README, contribution guidance, and a security reporting policy. The repository still has no selected software licence.

## 1. Production deployment and access

- Vercel project: `sentinelai`, linked to `Moana-star/SentinelAI`.
- Production URL: https://sentinelai-ruddy-pi.vercel.app
- Vercel reports a READY Production deployment for application commit `1d819336e6eaa3aad372019b48a07187dba4a836` (deployment `dpl_AZSc3P8avqUvwjbDW2RFPazkDU4E`). The production alias `sentinelai-ruddy-pi.vercel.app` includes the redesigned workspace navigation and research modules.
- The production application includes the Dataset Research Audit page and version-2 duplicate-feature/conflicting-label summary. The 9 December workspace refresh reorganises navigation into Security Operations, Research & Evaluation and Governance; removes the duplicate Notifications page; adds source-linked exploratory CI evidence to evaluation/comparison/explainability; improves audit filtering and provenance; adds audit/benchmark exports; and gives empty operational pages explicit next steps. Empty production alerts and runs remain empty rather than being populated with fabricated records.
- On 8 December 2026, Vercel SSO protection was changed to apply to preview deployments only. The production `.vercel.app` URL is configured for public evaluator access; preview deployments remain protected.
- No custom domain is attached. The application must enforce its own authentication and role permissions; do not rely on Vercel SSO as application authorization.

## 2. Verified infrastructure and recovery

| Component | Evidence | Result |
|---|---|---|
| Django API / Neon PostgreSQL | Production connection and migrations verified previously | Verified previously |
| Database migrations | 23 Django migration records on isolated restored branch | Verified |
| Encrypted PostgreSQL backup | Run `47831758332`; encrypted custom-format dump, SHA-256 manifest and artifact upload | Passed |
| Isolated PostgreSQL restore | Run `48058430047`; checksum, GPG decryption, archive validation, restore, 15 public tables and 23 migration rows | Passed |
| Scheduled worker | Run `48241965884`; validated the worker environment, completed production research audit v2 for the registered CICIDS2017 dataset, and found no approved run to process | Passed; audit report and event saved |
| Private Vercel Blob | Private store active and connected; last observed object count 0 | Configured, no existing object to recover |
| Private Blob recovery canary | Run `48063471546`; both upload/encrypt and restore/verify jobs succeeded; both canary objects deleted | Passed synthetic object recovery |

The successful PostgreSQL restore was performed into an isolated verification branch. It did not overwrite production. It does not include Vercel Blob objects and therefore does not establish full disaster recovery.

## 3. New private Blob recovery test

The repository now contains:
- `.github/workflows/sentinelai-blob-recovery-verify.yml`
- `scripts/verify_private_blob_recovery.py`

The workflow ran successfully on 8 December 2026 (run `48063471546`). It used a disposable synthetic CSV, wrote it to the private Blob store, verified authenticated read-back, created an AES-256 encrypted backup, transferred the encrypted artifact between two GitHub Actions jobs, restored to a second private object path, verified size and SHA-256, then deleted both canary objects. This proves the canary recovery path only.

Required GitHub environment secrets in `SENTINELAI_DATABASE_URL`:
- `BLOB_READ_WRITE_TOKEN`
- `BACKUP_ENCRYPTION_PASSPHRASE`

This is a recovery canary, not a backup of every dataset or model artifact. The canary test passed. The last observed Blob inventory contained zero objects, so no pre-existing user dataset object was available to restore.

## 4. Application workflow still requiring production evidence

The codebase contains authentication, owner-scoped permissions, CSV validation, approval gates, a scheduled worker, model evaluation, SHAP explanations, alert review and audit history. CI passes 50 Django tests, including a complete synthetic backend integration test from upload through administrator approval, worker execution, alert review, investigation and audit. This is local test storage, not proof of the production browser/Blob workflow.

However, a complete authenticated production journey has not yet been verified:
1. registration and sign-in with a real browser session;
2. private Blob upload and Django finalize;
3. background validation and stored validation report;
4. administrator feature/leakage review and approval;
5. queued experiment and worker processing;
6. persisted metrics, held-out predictions, model artifact and SHAP explanations;
7. alert triage, investigation, report export and audit trail;
8. owner-isolation checks using a second account.

A small synthetic demonstration CSV is available in the repository for a software smoke test. It is not a benchmark and must never be used to claim accuracy, generalisation or real network detection performance. A real research dataset must be admitted only after provenance, licence, permission, feature semantics and leakage review.

### Production CICIDS2017 intake audit — 9 December 2026

The scheduled production worker completed research audit version 2 against the private file for **CICIDS2017 — Friday Afternoon DDoS**. The report is saved in the dataset's production validation report and an audit event records completion.

| Check | Observed result |
|---|---:|
| Rows examined | 225,745 |
| Exact duplicate full rows | 2,633 |
| Repeated feature vectors excluding target | 2,633 |
| Conflicting-label duplicate rows / groups | 0 / 0 |
| `Fwd Header Length.1` equal to `Fwd Header Length` | 225,745 / 225,745 |
| Missing numeric values | 0 |
| Infinite values in `Flow Bytes/s` | 34 |
| Infinite values in `Flow Packets/s` | 34 |
| Distinct non-empty destination ports | 23,950 |

Port 80 accounted for 128,024 DDoS and 8,927 BENIGN rows. The most frequent ports 53 and 443 contained BENIGN rows only. This is a strong scenario-association warning, not proof of leakage by itself. The audit cannot establish capture-, host-, session- or temporal independence.

**Approval state remains `validated`, not `approved`.** No feature was automatically excluded and no model was trained. Required research actions: document exclusion of the exact duplicate header; handle infinite values using training-only preprocessing; investigate the 2,633 duplicate rows before splitting; run a with/without-`Destination Port` comparison using a stronger group/time-aware split; and verify provenance and licence with the source publisher. An authorised reviewer must make the approval decision.


## 5. Authentication and email

- Automated tests cover registration, sign-in, role assignment, password-reset token generation, single-use token completion and generic responses for unknown email addresses.
- Gmail SMTP transport settings are already present in Vercel (`smtp.gmail.com`, port `587`, STARTTLS enabled, implicit SSL disabled), and `FRONTEND_BASE_URL` points to the production app. However, the production `EMAIL_HOST_USER`, sensitive `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL` values are blank, so password-reset delivery is not configured or verified.
- The account owner must supply the Gmail sender address and create a Google App Password after enabling 2-Step Verification, then enter both privately in Vercel's encrypted Production environment settings. Set `DEFAULT_FROM_EMAIL` to a sender identity controlled by that account (for example `SentinelAI <sender@gmail.com>`). Never paste the password into chat or commit it.
- Redeploy after changing production environment variables and verify real delivery and password-reset completion. Do not claim this is complete until a real message is received and the reset token is successfully used.
- An earlier workspace observation showed the signed-in account as Research Evaluator, which is read-only. An authorised administrator must grant the least privilege needed for analyst testing and approve any research dataset. Do not bypass role controls for a demo.

## 6. Machine-learning evidence and limitations

### CICIDS2017 Friday-afternoon DDoS subset

- 225,745 rows; checksum-pinned acquisition and documented feature review.
- At the validation-selected threshold, one false alert among 14,757 benign held-out records (0.0068% FPR).
- One DDoS scenario only. Feature-fingerprint grouping is not proof of capture-, host-, session- or temporal independence. The unusually high result requires independent review and must not be generalized.

### UNSW-NB15 official partitions

- 175,341 training rows and 82,332 official test rows.
- The official test partition was preserved; exact feature overlaps were removed from the training side.
- Test macro-F1 was 0.86926.
- At the validation-selected alert threshold, 1,655 of 37,000 benign records were false alerts (4.473% FPR). The 1% validation cap did not transfer to the external test partition.

Both benchmark workflows are exploratory CI experiments, not independent replication, not production workspace dataset registrations and not proof of live-network effectiveness. A manual repeated-seed workflow has been added at `.github/workflows/sentinelai-repeated-benchmarks.yml`. The CICIDS2017 job completed successfully for seeds 42, 43 and 44: final held-out macro-F1 values 0.999880, 0.999880 and 0.999970. At the selected binary alert thresholds, benign false alerts were 1/14,757, 3/14,734 and 9/14,627; the raw multiclass confusion-matrix false alerts were 3, 2 and 0. UNSW-NB15 also completed: mean macro-F1 0.873037, with selected-threshold benign FPR 4.4730%, 3.3243% and 4.2135% across seeds. The selected model varied between XGBoost and Random Forest. These remain repeated runs on the same benchmark sources, not independent replications. CICIDS2017 is one DDoS subset and still needs stronger capture/session/time leakage review; UNSW false-positive rates remain above the 1% validation target. Full metrics are in `research/results/REPEATED-SEED-BENCHMARKS-20261208.md`. Duplicate/conflicting-label, feature semantics, capture/session/time leakage and controlled repeated-run reviews remain necessary.

## 7. Security and operational review

Implemented controls include server-side role permissions, owner-scoped querysets, CSRF-protected session authentication, throttling, bounded CSV validation, private Blob storage and append-only audit events. Automated tests and CI provide useful evidence, but no independent penetration test has been completed.

The frontend dependency audit workflow uses read-only repository permissions and installs from the committed lockfile. Backend and ML dependency auditing with `pip-audit` and high-severity/high-confidence Bandit scanning now pass in CI. The audit initially detected pytest 8.4.2 (`PYSEC-2026-1845`); the backend and ML test dependency constraints were raised to pytest 9.0.3 or later, and the subsequent audit passed.

## 8. Documentation, licensing and presentation

- Architecture, security, test plan and submission readiness records have been updated to reflect the verified state and outstanding limitations.
- The official UNB CICIDS2017 page states that the dataset is publicly available for researchers and asks users to cite the 2018 Sharafaldin, Lashkari and Ghorbani paper. The page does not identify an SPDX licence or expressly grant commercial reuse/redistribution rights. Treat this as research availability plus attribution guidance, not as a verified permissive open-source licence. See https://www.unb.ca/cic/datasets/ids-2017.html and DOI `10.5220/0006639801080116`.
- The registered file was acquired through a third-party Hugging Face mirror. Its exact repository/revision and file-level source hash must be recorded and matched to the original UNB distribution before claiming exact provenance. Prefer a fresh download from the official UNB link and compare hashes; if the hashes differ, document the transformation and do not silently relabel the mirror file as an original byte-for-byte copy.
- Until the publisher confirms otherwise, do not redistribute the dataset or claim commercial-use permission. Request written clarification from CIC/UNB if commercial deployment or redistribution is planned.
- The SentinelAI code repository currently has no open-source licence. The owner must choose code reuse terms separately; a dataset's terms do not license the software.
- Prepare screenshots only from a real, authorised test session. Clearly label synthetic data and do not fabricate operational counters or benchmark claims.
- Demonstration must state that SentinelAI analyses labelled flow datasets and supports human review; it does not monitor live networks or automatically block traffic.

## 9. Final assessment

**Status: not yet final-submission ready.**

The production alias `sentinelai-ruddy-pi.vercel.app` resolves to a READY deployment for commit `1d819336e6eaa3aad372019b48a07187dba4a836`. The refreshed workspace UI and source-linked benchmark evidence are deployed. The public landing-page HTML was successfully fetched without Vercel team authentication. Later commits update documentation, dependency constraints, CI workflows and automated integration tests without changing the product interface. Latest full CI run `48263036587` (run #441) passed all four jobs; the final follow-up commit adds direct links to detailed benchmark run records and also built successfully on Vercel. Interactive sign-in and the authenticated browser workflow still require a controlled user session. Vercel SSO protects preview deployments only; production is configured for public evaluator access. Production HTTPS redirection and one-year HSTS are configured. Encrypted PostgreSQL backup and isolated restore have passed. The synthetic private-Blob recovery canary has also passed. Remaining blockers are real authenticated end-to-end application testing, production email credentials/sender and delivery verification, independent security review, exact mirror-to-official-source provenance and any commercial-use clarification, stronger capture/session/time leakage evaluation, and a final interactive sign-in check from an unaffiliated browser. The production CICIDS2017 intake audit is complete, but its findings are not an approval decision.

The most valuable next proof is a complete synthetic software smoke test through the actual production UI, followed by the same lifecycle with a properly sourced and approved research dataset. Synthetic results must remain separate from scientific findings. The exact leakage experiment protocol is recorded in `docs/RESEARCH_REVIEW_PLAN.md`.
