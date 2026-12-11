# SentinelAI — submission readiness and release audit

**Verification date:** 11 December 2026  
**Repository:** `Moana-star/SentinelAI`  
**Default branch:** `main`  
**Feature branch:** `feat/professional-research-platform`  
**Assessment:** conditional submission as a research/software prototype; not verified as a production-ready security product.

## 1. Executive decision

SentinelAI has a substantial research-platform implementation, a passing automated test record for the latest application-code checkpoint, a READY feature-preview deployment for the current feature-branch head, and a READY public production deployment for a different `main` commit.

**Do not describe the entire feature branch as live in production.** PR #9 is open and unmerged. Its branch has diverged substantially from `main`, and GitHub currently reports the pull request as not mergeable. No merge, production promotion, or production data change was performed during this audit.

If the competition accepts a prototype, the project can be submitted with accurate scope and limitations, using the publicly deployed `main` version and only demonstrating capabilities verified in that version. Do not claim all PR #9 features are publicly deployed or fully operational. If the competition requires a complete production-verified user workflow, the project is not yet ready.

## 2. Repository and branch state

| Item | Verified state |
|---|---|
| Repository visibility | Public |
| Default branch | `main` |
| PR #9 | Open, unmerged |
| PR #9 head | `10f66183c458e96003a0ea73b41b06cb97261f5f` |
| PR #9 divergence | Substantially diverged from `main` |
| PR #9 mergeability | GitHub currently reports not mergeable |
| PR #10 | Separate open PR for overview operational insights |
| PR #10 head | `7d5b4e6c8a4a231fb3fd7723c4ce297283094472` |
| PR #10 mergeability | GitHub currently reports mergeable |
| PR #10 CI | Run `48776272702` completed successfully |

PR #10 is on `feature/overview-operational-insights`; it is not included in PR #9. Do not treat the two pull requests as one release. Reconcile the branch history and review the combined diff before any merge decision. The 255-commit/55-commit divergence is a release-management blocker, not a reason to force-merge or reset branches.

## 3. Deployment identity and public access

### Public production deployment

- Vercel project: `sentinelai`
- Public URL: https://sentinelai-naom6083-2980.vercel.app
- Latest checked READY production deployment: `dpl_5VyH8KjNJCwhuxna2KXMGcqxypkh`
- Deployed branch: `main`
- Deployed commit: `a0db69a028bc677b3955d60970d94f6564683722`
- Additional production alias: https://sentinelai-ruddy-pi.vercel.app

This is the public production release currently reported READY by Vercel. A READY deployment confirms the deployment state in Vercel; it does not by itself prove that sign-in, uploads, background jobs, email or the full research workflow work end to end.

### Current feature-branch preview

- Vercel project: `sentinelai-platform-preview`
- Last confirmed READY preview URL: https://sentinelai-platform-preview-mj62d2sfe-naom6083-2980.vercel.app
- Last confirmed READY deployment: `dpl_3M3aPnF6aeWsjJ3eML9kyP8J2Der`
- Last confirmed READY commit: `10f66183c458e96003a0ea73b41b06cb97261f5f`
- Last confirmed READY documentation preview: commit `774ba835e5b7ea192ca0c487df0dcb3ccd038903`, deployment `dpl_HraqyKZiWpnEuCCHZemk6zCPe4ck`, URL https://sentinelai-platform-preview-5n2xug1za-naom6083-2980.vercel.app. Subsequent documentation-only commits updated the release notes and readiness audit. The latest branch head has no matching Vercel deployment record or GitHub Actions run in the checked history; do not call that newest head deployed until Vercel reports READY for its exact SHA.
- Preview protection: enabled; use for authorised internal acceptance, not as an unauthenticated public judging URL.

The previously supplied URL https://sentinelai-878qe681p-naom6083-2980.vercel.app is also a READY deployment, but it belongs to the separate `feature/overview-operational-insights` branch at commit `dbc0cb6a593316506955756961cb1f031c5c97fc`. It is not the latest `main` production deployment and is not the current PR #9 preview. Do not use it as evidence that PR #9 is deployed.

## 4. CI and build evidence

### PR #9 feature branch

GitHub Actions run [48555104879](https://github.com/Moana-star/SentinelAI/actions/runs/48555104879) completed successfully on application-code commit `6de0ed8606b5c34f7094d2dc46f4e8d05b136e0d). All five jobs passed:

- Django API tests and system/security/migration checks;
- React production build;
- ML data-validation tests;
- backend dependency and static security audit;
- malware-scanner gateway tests.

The current feature-branch head is a later documentation commit, `10f66183c458e96003a0ea73b41b06cb97261f5f`. The checked GitHub Actions history returned no run for that exact documentation head. Vercel did build and report READY for that exact SHA. Describe the test evidence as passing on the preceding application-code checkpoint, not as a fresh CI run on every later documentation commit.

### PR #10

GitHub Actions run [48776272702](https://github.com/Moana-star/SentinelAI/actions/runs/48776272702) completed successfully on `feature/overview-operational-insights` commit `7d5b4e6c8a4a231fb3fd7723c4ce297283094472`. Its four jobs passed: Django API tests, React production build, ML tests and backend dependency/static security audit. This is separate evidence for PR #10, not PR #9.

## 5. Infrastructure and security evidence

### Verified by recorded checks

- Production PostgreSQL connectivity and migrations were previously verified.
- Encrypted PostgreSQL backup and isolated restore passed. The restore was performed in an isolated verification environment, not over production.
- A private Vercel Blob recovery canary passed upload, authenticated read-back, encryption, separate-path restore, SHA-256 verification and cleanup for synthetic test objects.
- Backend, ML and frontend automated tests passed at the recorded CI checkpoints.
- Backend/ML dependency audit and high-severity/high-confidence Bandit scan passed in the PR #9 CI run.
- Scanner gateway configuration, authentication, payload-limit and fail-closed behaviour passed isolated automated tests.

### Not yet accepted operationally

- **Private evidence storage:** the dedicated preview Blob store was recorded as unconnected and empty in the last acceptance inspection. An existing `BLOB_READ_WRITE_TOKEN` is present, but its association with the dedicated store and compatibility with the current storage adapter have not been proven. Follow the dry-run instructions in the Vercel acceptance runbook; stop if the proposed operation replaces or broadens the existing token.
- **Malware scanning:** the scanner gateway and ClamAV integration have tests, but the separate HTTPS gateway has not passed live benign-file, EICAR and fail-closed acceptance in the selected preview environment. ClamAV port 3310 must not be exposed publicly.
- **Threat intelligence:** the VirusTotal provider key is not configured in the isolated preview; provider response, timeout and rate-limit handling still need live acceptance.
- **Email:** main-project SMTP environment metadata has been inspected, but successful real Gmail delivery, verification, invitation and password-reset completion have not been demonstrated. The isolated preview still needs its own sender credentials if those flows are to be tested there. Do not claim email delivery works solely because settings exist.
- **M-Pesa:** do not run a live production payment as a test. The isolated preview needs Daraja sandbox credentials and callback configuration before STK Push, callback, STK Query, receipt persistence, cancellation/failure and entitlement expiry can be accepted.
- **Access control:** two-account workspace/project/dataset/case/evidence isolation, viewer write-denial and session revocation still require controlled browser acceptance.
- **Independent review:** an independent security/penetration review has not been completed.
- **Worker observability:** scheduled GitHub Actions worker execution has completed prior production audit work, but the application health view must not be described as reporting a verified worker heartbeat unless it actually displays a current heartbeat or equivalent evidence.

A passing mocked test, configured environment variable, queued job or READY deployment is not equivalent to a successful live integration test.

## 6. Dataset provenance and research integrity

### CICIDS2017 Friday-afternoon DDoS

The production intake audit examined 225,745 rows and recorded:

- 2,633 exact duplicate full rows and 2,633 repeated feature vectors;
- zero conflicting-label duplicate rows/groups;
- `Fwd Header Length.1` identical to `Fwd Header Length` in all 225,745 rows;
- no missing numeric values;
- 34 infinite values in each of `Flow Bytes/s` and `Flow Packets/s`;
- a strong destination-port/label association that needs scenario/capture-leakage review.

**Dataset state: validated, not research-approved.** The audit did not automatically remove features or train a model. Human approval, documented feature decisions, training-only handling of non-finite values, duplicate review, and stronger capture/session/time-aware evaluation remain necessary.

The registered production file was acquired through a third-party Hugging Face mirror. Its exact repository revision and file-level checksum have not yet been conclusively matched byte-for-byte to the original UNB distribution. Do not call it an official byte-for-byte UNB copy until that comparison is complete. Record the mirror as the source actually used and obtain the publisher's current terms/citation guidance. The UNB page requests citation but does not provide a clearly identified permissive SPDX licence or unrestricted commercial redistribution grant. Do not claim commercial reuse or redistribute the dataset without clarification.

### Exploratory benchmark results

- **CICIDS2017 Friday DDoS subset:** repeated-seed mean held-out macro-F1 was 0.999910. At the selected binary alert thresholds, 13 of 44,118 benign records were false alerts (0.0295% aggregate FPR). This is one DDoS scenario and one family of splitting protocols; it does not establish capture/session/time independence or broad generalisation.
- **UNSW-NB15 official test partition:** repeated-seed mean macro-F1 was 0.873037. Mean thresholded benign false-positive rate was 4.0036%, above the 1% validation target. Do not tune on the already-used official test partition.

These are exploratory CI experiments, not independent replications, not production workspace runs and not evidence of live-network effectiveness. Do not compare the two dataset scores as a direct model contest because the datasets and evaluation protocols differ.

## 7. Demo readiness

The repository's [4–5 minute demo script](DEMO_SCRIPT.md) is suitable as a presentation plan, subject to the following release boundary:

1. Use the public production URL for a public evaluator unless the evaluator has authorised access to the protected preview.
2. Demonstrate only capabilities present in the exact deployment being shown. PR #9-only features must not be described as live on `main` until the branch has been safely integrated and deployed.
3. Use the labelled synthetic CSV for a software workflow demonstration unless a real dataset has documented provenance, terms, feature review and research approval.
4. Public registration creates a read-only Research Evaluator account. An authorised administrator must provision a separate analyst account and, where required, an administrator account for approval. Do not bypass role controls.
5. If a real browser workflow has not been completed in advance, do not improvise it during judging. Use genuine screenshots or CI evidence and clearly state which are software-test evidence.
6. Do not demonstrate password reset as a working email feature until a real email is received and the reset token is successfully used.
7. Do not initiate real M-Pesa payments or expose credentials, tokens, private files or personal network identifiers.

The production UI's authenticated, complete dataset-to-alert journey and the PR #9 preview's external integrations still need acceptance testing. Therefore the demo is **conditionally ready as a carefully scoped prototype presentation**, not certified as a fully verified operational product.

## 8. Final checklist before submission

- [ ] Confirm the competition accepts a research/software prototype rather than requiring production certification.
- [ ] Choose one target deployment and state its exact branch, commit and URL in the submission.
- [ ] Ensure screenshots and video show the same deployed version being described.
- [ ] Do not claim PR #9 changes are live on public production while PR #9 remains unmerged.
- [ ] Run a controlled browser smoke test with authorised analyst and administrator accounts.
- [ ] Clearly label synthetic demo data and separate it from benchmark evidence.
- [ ] Include benchmark limitations, dataset source and licence caveats.
- [ ] Remove secrets and personal/sensitive data from screenshots and exported reports.
- [ ] Keep production payments, evidence purge and deployment promotion out of the demo.
- [ ] Decide and add a software licence if the competition requires one.

## 9. Recommended submission wording

> SentinelAI is an explainable, dataset-driven network intrusion-detection research platform. It validates labelled network-flow datasets, supports controlled machine-learning evaluation, provides SHAP-based model explanations, and helps analysts review model-generated alerts through an auditable workflow. Current benchmark results are exploratory and dataset-specific. The platform is intended for authorised offline research and human-led analysis; it is not a live network sensor or automated blocking system.

**Final status:** conditional go for submission as a research prototype if the competition permits the stated scope. No-go for claims of full production readiness, live network protection, independently validated generalisation, or complete operational acceptance.
