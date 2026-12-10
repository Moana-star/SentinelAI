# SentinelAI administrator access setup

## Account roles

Public registration is enabled. New registrations receive only the **Research Evaluator** role. Research Evaluators can view their permitted workspace records but cannot approve datasets or perform administrator actions.

The workspace screenshot used during release review showed the signed-in account as **Research Evaluator**. Do not assume that account has administrator permissions. An authorised administrator must grant the Security Analyst or Administrator role through Django admin or the approved bootstrap process.

## Before creating an administrator

1. Check whether an administrator account already exists.
2. If an administrator exists, sign in with that account and grant the required least-privilege role to the existing user. Do not create another superuser.
3. Only if no administrator exists, use the one-time bootstrap workflow below.

## One-time secure bootstrap (only when no administrator exists)

1. Open the repository's GitHub **Settings → Environments → SENTINELAI_DATABASE_URL**.
2. Add the following environment secrets. Never put their values in source code, issues, pull-request comments, or chat:
   - `SENTINELAI_ADMIN_USERNAME`: a new, unique administrator username.
   - `SENTINELAI_ADMIN_EMAIL`: an email address you control.
   - `SENTINELAI_ADMIN_PASSWORD`: a unique password of at least 14 characters.
3. Open **Actions → Bootstrap SentinelAI production administrator**.
4. Select the `vercel-neon-deployment` branch, run the workflow, and enter `BOOTSTRAP_ADMIN` in its confirmation input.
5. Confirm that the job succeeds. It creates the three SentinelAI role groups and creates the first superuser only if that username does not already exist. It does not reset an existing user's password or automatically elevate an existing Research Evaluator account.
6. After the production release is updated, sign in at https://https://sentinelai-platform-preview-jkdj8bpki-naom6083-2980.vercel.app and verify the authenticated workspace.

The workflow reuses the existing `SENTINELAI_DATABASE_URL` and `DJANGO_SECRET_KEY` environment secrets. It does not print secret values. Never enable public self-registration for the administrator account.

## After setup

- Use the administrator account only for administration.
- Grant Security Analyst or Research Evaluator roles separately according to least privilege.
- Keep the normal day-to-day account separate from the superuser.
- Record dataset approval decisions and research-review notes; do not approve datasets solely because structural CSV validation passed.
