# SentinelAI database backup and restore procedure

## Current backup state

- Neon project: `sentinelai-production`.
- Production branch: `production` (`br-late-sea-bj573ty3`).
- A manual pre-release Neon snapshot was created on 7 December 2026:
  - Name: `sentinelai-production-pre-release-2026-12-07`
  - Snapshot ID: `snap-shiny-field-bjxgl2f6`
  - Expiry: 6 January 2027 UTC.
- Neon automatic snapshot scheduling is not enabled for this project on its current plan. Branch protection is also unavailable on the current plan.
- A restore verification was completed into a separate branch, `sentinelai-restore-verification-2026-12-07` (`br-soft-hall-bjxdr2w7`). The restored branch reached READY. Its schema contained the expected SentinelAI and Django tables; read-only checks matched production: 23 migration rows, 0 dataset records and 1 user record. The verification branch is set to expire on 14 December 2026. Production was not overwritten.
- `.github/workflows/sentinelai-neon-backup.yml` provides a weekly encrypted PostgreSQL backup (Sunday 02:00 UTC) and manual dispatch. It creates a PostgreSQL custom-format dump, encrypts it with GPG AES-256, removes the plaintext dump, and stores only the encrypted archive and checksum manifest as a 30-day GitHub Actions artifact.
- The workflow is present but is not operational until the two required GitHub environment secrets are configured and a successful run is observed.

## Required GitHub environment secrets

In GitHub repository **Settings → Environments → SENTINELAI_DATABASE_URL**, configure:

- `SENTINELAI_DATABASE_URL`: the Neon production pooled PostgreSQL connection URL.
- `BACKUP_ENCRYPTION_PASSPHRASE`: a unique, high-entropy passphrase used only for backup encryption.

Do not put either value in the repository or send it in chat. Keep a secure copy of the backup passphrase in an approved password manager; without it, encrypted artifacts cannot be restored.

## Run and verify a backup

1. Open GitHub **Actions → SentinelAI encrypted Neon backup**.
2. Choose **Run workflow** on `main` for the first verification.
3. Confirm the job connects to Neon and creates the encrypted artifact.
4. Confirm the artifact contains only `sentinelai-production.dump.gpg` and `sentinelai-backup-manifest.txt`; the unencrypted dump must be deleted before upload.
5. Download the artifact and verify its encrypted SHA-256 against the manifest.
6. Repeat after the weekly Sunday schedule; verify that the artifact is retained for 30 days.

## Restore test (never overwrite production for a test)

1. Create a new Neon restore branch/database from the current production state or an empty test branch.
2. Download a recent encrypted backup artifact from GitHub Actions.
3. Verify the encrypted file checksum from the manifest.
4. Decrypt it locally in a trusted environment:

   ```bash
   gpg --batch --pinentry-mode loopback --output sentinelai-production.dump --decrypt sentinelai-production.dump.gpg
   ```

   GPG will request the passphrase. Do not put the passphrase in shell history or logs.
5. Inspect the archive before restoring:

   ```bash
   pg_restore --list sentinelai-production.dump
   ```

6. Restore into the **new test database**, not the production database:

   ```bash
   pg_restore --no-owner --no-acl --dbname="$RESTORE_DATABASE_URL" sentinelai-production.dump
   ```

7. Verify Django migrations, expected tables, record counts, authentication, API health and audit history against the restored test database.
8. Record the restore date, source artifact, checksum, test results and any recovery-time/data-loss observations.
9. Delete the local plaintext dump securely after verification.

The 7 December snapshot restore test confirmed the database snapshot can be restored into a new branch and that the Django schema/migration history is present. It did not test application sign-in against the restored branch or restore any Vercel Blob objects.

## Important storage boundary

The PostgreSQL dump does **not** include private Vercel Blob objects. Uploaded CSV files and trained model artifacts need a separate encrypted object-storage backup/export procedure and a restore test. Do not claim full disaster recovery until both the database and private Blob objects have been backed up and restored together.

## Recovery policy

- Prefer Neon point-in-time recovery or a new branch restore when available.
- Use the encrypted GitHub dump for an independent logical restore into a new branch/database.
- Validate the restored environment before switching any production connection.
- Never finalize a Neon restore over the production branch or overwrite production data without explicit owner approval.
