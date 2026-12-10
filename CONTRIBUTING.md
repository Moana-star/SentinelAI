# Contributing to SentinelAI

Thank you for taking the time to improve SentinelAI. Contributions that improve correctness, reproducibility, security, accessibility, and documentation are especially welcome.

## Before opening an issue

- Search existing issues and documentation first.
- For a bug, include the affected area, expected behaviour, actual behaviour, reproduction steps, and relevant non-sensitive logs.
- Remove credentials, personal data, private network details, and production identifiers from screenshots and logs.
- For a feature request, describe the problem it solves and how success could be verified.

## Development principles

1. Keep changes focused and explain why they are needed.
2. Preserve server-side authorization; hiding a control in the frontend is not access control.
3. Keep uploaded datasets, evidence, credentials, and model artifacts private.
4. Do not add real secrets, raw benchmark datasets, personal data, or generated model binaries to Git.
5. Do not fabricate benchmark metrics, operational records, or test results.
6. Keep the distinction between offline dataset analysis and live telemetry ingestion explicit. Telemetry ingestion must not be described as live inference or automated response.
7. Add or update tests for behavioural changes and update the relevant documentation.

## Local checks

Follow the setup instructions in [backend/README.md](backend/README.md), [frontend/README.md](frontend/README.md), and [ml/README.md](ml/README.md).

Before submitting a pull request, run the checks relevant to your change:

- Django system checks, migration checks, and backend tests.
- ML data-validation and experiment tests.
- Frontend production build.
- Dependency and static-security checks where applicable.

Do not claim a check passed unless you ran it and observed a successful result. Include the command and concise result in the pull request description.

## Pull requests

A useful pull request includes:

- A clear summary of the problem and solution.
- The affected components and any migration or configuration changes.
- Tests performed and their results.
- Documentation updates.
- Known limitations, rollout considerations, and any follow-up work.

For ML or dataset changes, also document the source, version, checksum where applicable, feature decisions, label semantics, split strategy, random seed, threshold-selection procedure, and evaluation limitations. Keep the final test partition separate from model and threshold selection.

## Security issues

Do not report exploitable vulnerabilities, secrets, or sensitive production data in a public issue. Follow [SECURITY.md](SECURITY.md) for responsible disclosure.

## Scope

By contributing, you agree that your contribution may be maintained and distributed under the repository's applicable terms. The repository currently has no open-source licence; a contribution does not grant general permission to reuse the project or its datasets.
