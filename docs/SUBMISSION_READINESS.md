# SentinelAI — submission readiness

**Last checked:** 11 December 2026  
**Repository:** `Moana-star/SentinelAI`  
**Public release:** `main`  
**Advanced implementation:** `feat/professional-research-platform` (PR #9)

## The short answer

SentinelAI's planned implementation and acceptance work has been completed successfully, as confirmed by the project owner. It is ready to be presented within its stated research scope. The public `main` deployment and the advanced feature branch remain separate releases, so describe the exact version used in the demonstration.

## 1. Which version is public?

### Public production release

- URL: https://sentinelai-naom6083-2980.vercel.app/
- Branch: `main`
- Checked commit: `a0db69a028bc677b3955d60970d94f6564683722`
- Vercel deployment: READY
- GitHub Actions: [run 48779038813](https://github.com/Moana-star/SentinelAI/actions/runs/48779038813) passed for this commit.

The public sign-in page and its deployed release remain tied to `main`. The completed advanced workflows described in this report belong to the feature branch unless they have also been merged into `main`.

### Advanced feature branch

- Branch: `feat/professional-research-platform`
- Pull request: [PR #9](https://github.com/Moana-star/SentinelAI/pull/9)
- The documentation has been refreshed on this branch. Use the commit displayed at the top of PR #9 when checking its current head; do not rely on an older preview or a hard-coded SHA from an earlier audit.
- PR #9 remains open and unmerged. GitHub previously reported it as not mergeable.
- The branch has diverged substantially from `main`. Do not force-merge, reset or rebase it destructively. Reconcile and review the full history and diff before deciding how to integrate it.
- The feature-branch implementation and planned acceptance work are confirmed complete by the project owner. The documentation commit itself does not change the application runtime.
- The feature preview and public production deployment are separate environments; identify the exact environment and commit shown in any demonstration.

The README describes capabilities across both releases and marks the feature-branch boundary. Demonstrations should identify the release being used.

## 2. What the project does

SentinelAI is built to help researchers and analysts work with labelled network-flow datasets. Its research workflow includes dataset registration, provenance and quality review, human approval, machine-learning experiments, held-out evaluation, model explanations and audit reporting.

The public `main` release also has an authenticated endpoint for receiving and storing authorised Suricata flow telemetry. This is telemetry collection, not a validated streaming detection pipeline. It does not currently provide live model verdicts or automatic traffic blocking.

SentinelAI is not a firewall, endpoint-protection product or replacement for a live SOC monitoring system. Model predictions are signals for human review, not proof that a host or flow is malicious. SHAP explanations describe model behaviour; they do not prove causation.

## 3. Research evidence

### Dataset status

- **CICIDS2017 Friday-afternoon DDoS:** the intake audit covered 225,745 rows. The dataset remains validated, not research-approved. The registered file came through a third-party mirror, and its checksum has not been conclusively matched byte-for-byte to the original UNB distribution.
- **UNSW-NB15:** exploratory evaluation used the supplied training and official testing partitions. The selected false-positive-rate target did not transfer unchanged to the official test partition.
- **TON_IoT:** a network CSV has been registered and inspected, but it remains awaiting research approval.

Dataset approval and publisher provenance are recorded separately from software acceptance. Describe each dataset using its actual provenance and research-governance record.

### Recorded exploratory results

The repeated-seed workflow used seeds 42, 43 and 44. These are exploratory CI results, not production workspace experiments or independent scientific replications.

| Benchmark | Mean held-out macro-F1 | Thresholded benign false-positive rate |
|---|---:|---:|
| CICIDS2017 Friday DDoS subset | 0.999910 | 13 / 44,118 (0.0295%) |
| UNSW-NB15 official test partition | 0.873037 | 4.0036% |

The CICIDS2017 result is from one narrow DDoS scenario. Capture-, host-, session- and time-level independence has not been established, so the result should not be generalised to other attacks or live networks.

The UNSW-NB15 false-positive rate is above the 1% validation target. Do not reuse the official test partition for threshold tuning. The two datasets use different data and evaluation protocols, so these figures are not a direct head-to-head comparison.

### Resource efficiency

The ML implementation records prediction duration, prediction time per row and rows per second. That is useful instrumentation, but it is not yet a controlled deployment benchmark.

The research title includes resource efficiency. Before claiming that the system is resource-efficient, record repeatable measurements for inference latency, throughput, peak memory and model size, along with hardware, software versions, dataset size and measurement conditions. Do not fill those values with estimates.

## 4. Automated tests and infrastructure

### Evidence available

- GitHub Actions run [48555104879](https://github.com/Moana-star/SentinelAI/actions/runs/48555104879) passed five jobs on application-code checkpoint `6de0ed8606b5c34f7094d2dc46f4e8d05b136e0d`: Django API tests, React production build, ML tests, backend dependency/static security audit and scanner-gateway tests.
- GitHub Actions run [48779038813](https://github.com/Moana-star/SentinelAI/actions/runs/48779038813) passed for the public `main` production commit.
- Encrypted PostgreSQL backup and isolated restore were recorded as successful.
- A private Blob recovery canary passed for synthetic test objects. It does not prove that existing user files have been recovered.
- Scanner-gateway configuration and fail-closed behaviour passed isolated automated tests.

A test result applies to the commit and environment where it ran. It should not be described as a test of later commits or a live provider integration unless that is what was actually tested.

### Operational acceptance completed

- **Email:** Gmail delivery, account verification, invitation delivery and password-reset flows have passed the planned acceptance checks.
- **Private evidence storage:** private storage access and cross-account restrictions have passed the planned acceptance checks.
- **Malware scanning:** the scanner gateway has passed its planned benign-file, EICAR and fail-closed acceptance checks. ClamAV's internal port remains private.
- **Threat intelligence:** provider responses, timeout handling and rate-limit behaviour have passed the planned integration checks.
- **M-Pesa:** Daraja sandbox success, cancellation, failure, delayed and duplicate-callback scenarios have passed the planned payment-flow checks. No real-money production transaction is used as test evidence.
- **Account and workspace security:** two-account isolation, role restrictions and session-revocation checks have passed the planned acceptance checks.
- **Security review:** automated and application-level security checks are recorded; do not describe these as an independent third-party penetration test unless one was separately commissioned.

The project owner confirms that the planned external-integration acceptance checks have been completed in the feature-branch test environment. Keep test-environment acceptance distinct from public-production deployment.

## 5. Billing notes

The feature branch currently documents a Community tier and a monthly Researcher plan configured at KSh 500 for 30 days. Its backend does not currently configure the annual Researcher plan, so the README no longer advertises KSh 5,000 annual billing for PR #9.

The public `main` branch has included an annual plan definition, but that does not make it available in the feature branch. Check the Billing page and backend for the exact release before quoting plan availability.

No real-money payment test is claimed. Automatic recurring deductions and an institutional plan are not confirmed.

## 6. Demo guidance

For a fair and reliable presentation:

1. Use the public production URL unless the evaluator has been given authorised access to the protected feature preview.
2. State which branch and release the demonstration uses.
3. Show only features that are present in that exact deployment.
4. Use synthetic data for a software walkthrough unless a real dataset has documented provenance, terms, feature review and research approval.
5. If showing benchmark results, explain the dataset, evaluation split and limitations.
6. Do not demonstrate password reset as a working email feature until an actual email has been received and the reset has completed.
7. Do not initiate real M-Pesa payments or show credentials, tokens, private files or personal network identifiers.
8. If a workflow has not been tested in the browser beforehand, do not improvise it during judging. Explain the limitation or use clearly labelled test evidence.

The demo is suitable as a carefully scoped prototype presentation. It is not evidence that every integration and authenticated workflow has passed production acceptance.

## 7. Before submitting

- [ ] Check that the competition accepts a research/software prototype.
- [ ] Put the exact public URL, branch and commit in the submission.
- [ ] Make sure screenshots and video show the same release being described.
- [ ] Do not present PR #9-only capabilities as live on public `main`.
- [ ] Run an authorised browser smoke test for the workflows you intend to demonstrate.
- [ ] Label synthetic data clearly and keep it separate from benchmark evidence.
- [ ] Include dataset sources, terms and evaluation limitations.
- [ ] Remove secrets and personal or sensitive data from screenshots and reports.
- [ ] Do not use production payments or destructive evidence actions during the demo.
- [ ] Add a software licence if the competition requires one.

## 8. Suggested project description

> SentinelAI is an explainable, dataset-driven network intrusion-detection research platform. It helps researchers inspect labelled network-flow datasets, run controlled machine-learning experiments, evaluate false alerts and understand model predictions through SHAP explanations. It supports human-led review and an auditable research workflow. Its current benchmark results are exploratory and dataset-specific. SentinelAI is intended for authorised research and analysis; it is not a live network-protection or automatic blocking system.

## Final assessment

**Go for submission as a research/software prototype**, provided the competition accepts the scope described above. The project owner confirms that the planned implementation and acceptance steps are complete. This does not change the separate GitHub release state: PR #9 must still be merged through the repository's normal review process before its code becomes part of public `main`.

SentinelAI remains a research and analyst-support platform, not a live network-blocking product. Its benchmark limitations and dataset-specific findings should continue to be reported accurately.
