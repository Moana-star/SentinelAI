# Initial SentinelAI administrator setup

The production database currently has no Django users or SentinelAI role groups. The public login screen therefore loads, but no one can sign in yet.

## One-time secure setup

1. Open the repository's GitHub **Settings → Environments → SENTINELAI_DATABASE_URL**.
2. Add these three environment secrets. Do not put their values in source code, issues, or chat.

   - `SENTINELAI_ADMIN_USERNAME`: the administrator username you want.
   - `SENTINELAI_ADMIN_EMAIL`: an email address you control.
   - `SENTINELAI_ADMIN_PASSWORD`: a unique password of at least 14 characters.

3. Open **Actions → Bootstrap SentinelAI production administrator**.
4. Select the `vercel-neon-deployment` branch, run the workflow, and type `BOOTSTRAP_ADMIN` into its confirmation input.
5. Confirm that the job succeeds. It creates the three SentinelAI role groups and creates the first superuser only if that username does not already exist. It never resets an existing administrator's password.
6. Sign in at https://sentinelai-platform-preview.vercel.app and verify the authenticated workspace.

The workflow reuses the existing `SENTINELAI_DATABASE_URL` and `DJANGO_SECRET_KEY` environment secrets. It does not print secret values. Do not enable public self-registration for this administrator account.

## After setup

Create separate least-privilege accounts for Security Analysts and Research Evaluators through the Django admin or a reviewed administrative process. Do not share the superuser account for routine analyst work.
