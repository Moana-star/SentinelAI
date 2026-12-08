# SentinelAI database backup and restore procedure

## Verified backup and recovery state

- Neon project: `sentinelai-production`.
- Production branch: `production` (`br-late-sea-bj573ty3`).
- A manual pre-release Neon snapshot was created on 7 December 2026:
  - Name: `sentinelai-production-pre-release-2026-12-07`
  - Snapshot ID: `snap-shiny-field-bjxgl2f6`
  - Expiry: 6 January 2027 UTC.
- A snapshot restore verification was completed into the separate branch `sentinelai-restore-verification-2026-12-07` (`br-soft-hall-bjxdr2w7`). It reached READY and contained the expected SentinelAI/Django tables; read-only checks observed 23 migration rows and 1 user record. Production was not overwritten.
- On 8 December 2026, the encrypted logical-backup workflow completed successfully (GitHub Actions run `47831758332`). It connected to production, created a PostgreSQL custom-format dump, encrypted it using GPG AES-256, generated a SHA-256 manifest, removed the plaintext dump before upload, and uploaded artifact `sentinelai-neon-backup-47831758332`.
- The successful backup artifact is retained by GitHub Actions for 30 days. Its successful creation proves the backup job's production database connection and encryption configuration work. It does not, by itself, prove that the artifact can be restored.
- A separate dump-restore verification branch was created on 8 December 2026: `sentinelai-dump-restore-verification-2026-12-08` (`br-plain-bar-bj1xi15o`). Its dedicated read-write compute endpoint is active. The branch is isolated from production.
- `.github/workflows/sentinelai-neon-restore-verify.yml` provides a manually triggered, guarded restore test. **The dump restore remains pending** until the restore URL secret is configured and the workflow passes.

## GitHub environment configuration

In GitHub repository **Settings → Environments → SENTINELAI_DATABASE_URL**, configure:

- `SENTINELAI_DATABASE_URL`: existing production connection URL used by the backup workflow.
- `BACKUP_ENCRYPTION_PASSPHRASE`: the same high-entropy passphrase used to encrypt the backup.
- `SENTINELAI_RESTORE_DATABASE_URL`: connection URL for the dedicated isolated Neon verification branch `br-plain-bar-bj1xi15o`, database `neondb`. Use the branch's connection details in the Neon Console. Do not use the production URL.

The restore workflow enforces an endpoint allowlist for the dedicated verification compute endpoint and refuses to run against any other host. Keep all connection URLs and the encryption passphrase in GitHub Environment secrets; never commit them or send them in chat. Keep a secure copy of the passphrase in an approved password manager.

## Run the encrypted backup

1. Open GitHub **Actions → SentinelAI encrypted Neon backup**.
2. Choose **Run workflow** on `main`.
3. Confirm the job succeeds and uploads an artifact named `sentinelai-neon-backup-<run-id>`.
4. Confirm the artifact contains only `sentinelai-production.dump.gpg` and `sentinelai-backup-manifest.txt`; the plaintext dump must be removed before upload.
5. The workflow also runs weekly on Sunday at 02:00 UTC.

## Run the isolated dump-restore verification

1. Confirm `SENTINELAI_RESTORE_DATABASE_URL` points to the dedicated branch listed above, not production.
2. Open GitHub **Actions → SentinelAI encrypted backup restore verification** and choose **Run workflow** on `main`.
3. For `backup_run_id`, enter the successful backup run ID (for example, `47831758332`).
4. For `confirm_restore`, enter exactly `RESTORE-TO-ISOLATED-BRANCH`.
5. The workflow downloads the artifact from that run, verifies its SHA-256 checksum, decrypts it in the runner, checks that the PostgreSQL archive is readable, and restores it to the allowlisted isolated Neon endpoint using `pg_restore`.
6. It verifies that public tables and Django migration records exist, then writes a concise result to the GitHub Actions job summary.
7. Review the run and summary. A successful run verifies logical PostgreSQL dump recovery into the isolated branch. It does not verify Vercel Blob objects, application sign-in against the restored branch, or end-to-end dataset processing.

The workflow uses `--clean --if-exists` only against the isolated verification endpoint, replacing objects represented by the archive on that test branch. It must never be pointed at production. The runner removes the decrypted dump from its workspace after the job.

## Manual recovery reference

If a manual recovery is required, first create a separate non-production Neon branch. Verify the encrypted artifact checksum against the manifest, decrypt in a trusted environment without putting the passphrase in shell history or logs, inspect with `pg_restore --list`, and restore with `pg_restore --no-owner --no-acl` into the test database. Validate migrations, tables, record counts, authentication, API health and audit history before considering any production change. Never restore over production as a test.

## Important storage boundary

The PostgreSQL dump does **not** include private Vercel Blob objects. The private Blob store was last observed to contain zero objects, so there is currently no real uploaded-object recovery to demonstrate. Uploaded CSV files and trained model artifacts need a separate encrypted object-storage export/backup procedure and restore test. Do not claim full disaster recovery until database and private Blob object recovery have both been tested.

## Recovery policy

- Prefer Neon point-in-time recovery or a new branch restore when available.
- Use the encrypted GitHub dump for an independent logical restore into a new branch/database.
- Validate the restored environment before switching any production connection.
- Never finalize a Neon restore over the production branch or overwrite production data without explicit owner approval.
