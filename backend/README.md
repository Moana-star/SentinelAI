# SentinelAI backend

Django REST Framework API for SentinelAI. The backend includes authenticated dataset registration, research approval, queued experiment runs, model artifact storage, SHAP-backed test-split alerts, investigations and an append-only audit trail.

**Execution boundary:** HTTP requests only queue research work. Model fitting and SHAP calculations run in the separate Django management-command worker, never inside an API request. The worker evaluates held-out rows from an approved labelled CSV; this is benchmark analysis, not live network monitoring or automated blocking.

## Local setup (Windows PowerShell)

From the repository root:

```powershell
Copy-Item .env.example .env
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
cd ..
pip install -e "ml[explain]"
cd backend
python manage.py migrate
python manage.py setup_sentinel_roles
python manage.py createsuperuser
python manage.py runserver
```

Open:
- Health: `http://127.0.0.1:8000/api/health/`
- API overview: `http://127.0.0.1:8000/api/overview/`
- Django admin: `http://127.0.0.1:8000/admin/`

Sign in with a superuser or assign a user to one of the role groups in Django admin. The `setup_sentinel_roles` command creates Administrator, Security Analyst and Research Evaluator groups.

## Background worker

In a second PowerShell terminal, activate the backend virtual environment and run:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py process_detection_runs --max-runs 1
python manage.py process_cross_dataset_evaluations --max-evaluations 1
```

The command claims queued work, verifies that the dataset is still research-approved and that its stored SHA-256 matches the approved record, runs the reproducible ML experiment, writes the fitted model to private Django file storage, generates bounded SHAP explanations, and stores alerts only for model-flagged records in the held-out test partition.

To keep a worker polling for queued work:

```powershell
python manage.py process_detection_runs --watch --poll-interval 5
```

## Private CSV validation worker

Direct-to-Blob uploads are registered as pending and must be inspected before
they can be approved for experiments. Run this bounded command from a trusted
worker environment with the same Django settings, Neon database and private
Blob token:

```powershell
python manage.py validate_pending_datasets --max-datasets 1 --stale-after-minutes 30
```

To validate one specific registered upload:

```powershell
python manage.py validate_pending_datasets --dataset-id DATASET_UUID
```

The worker streams the private Blob into a temporary file (not process memory),
enforces the configured maximum file size, verifies the registered byte count,
and uses the shared CSV inspector to calculate SHA-256, count rows/features,
check the target column and label completeness, and run the feature-schema
audit. It persists the validation report and an audit event. Only datasets
whose basic checks pass move to `validated`; research approval remains a
separate administrator/research-review decision. Validation errors do not
grant approval. Infrastructure failures are recorded as retryable. Interrupted `processing` claims are eligible for recovery after the configured stale interval (default 30 minutes; adjustable from 5 minutes to 24 hours).

Do not run this command inside a Vercel Function or on every web request.
It is a one-shot management command intended for a bounded job runner. A
production scheduler/queue trigger and end-to-end Blob/Neon integration test
are still required before automated production processing is enabled.

Use one worker with SQLite for local development. The scheduled production runner uses PostgreSQL and Vercel Blob, with GitHub Actions concurrency preventing overlapping scheduled invocations. The worker uses database row locking where supported. Run it as a bounded job outside Django web-process startup hooks; do not start a persistent `--watch` loop inside Vercel Functions.

A queued run must include:
- the exact benign label used in the CSV;
- dataset version, source URL, licence/terms and actual download date;
- a JSON keep/exclude decision with a written rationale for every feature flagged by the ML schema audit;
- an explicit research-justified alert false-positive-rate cap and reproducible seed (defaults are 1% and 42).

Example configuration submitted to `POST /api/runs/`:

```json
{
  "dataset": "APPROVED_DATASET_UUID",
  "model_version": "sentinelai-baseline-v1",
  "configuration": {
    "benign_label": "BENIGN",
    "feature_decisions": {
      "Flow ID": {
        "decision": "exclude",
        "reason": "Unique flow identifier; excluded to reduce memorisation and split-overlap risk."
      },
      "Timestamp": {
        "decision": "exclude",
        "reason": "Capture chronology requires a separate time-aware evaluation protocol."
      }
    },
    "provenance": {
      "dataset_version": "Record the actual archive/version",
      "source_url": "https://www.unb.ca/cic/datasets/ids-2017.html",
      "licence": "Record the actual applicable dataset terms",
      "download_date": "2026-12-02"
    },
    "random_state": 42,
    "n_estimators": 150,
    "max_benign_fpr": 0.01
  }
}
```

This is an illustrative payload only. Replace the sample columns, benign label, archive/version, licence and date with the facts for the actual CSV. Never copy an example licence or date as if verified. The worker stops if feature decisions do not exactly cover the columns flagged by the schema audit.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/overview/` | Persisted dashboard counts |
| GET | `/api/auth/sessions/` | List the authenticated user’s active sessions |
| DELETE | `/api/auth/sessions/{session_id}/` | Revoke one of the authenticated user’s sessions |
| GET, PATCH | `/api/notifications/` | List owner-scoped in-app notifications and update read state |
| GET | `/api/datasets/` | List registered datasets |
| GET, PATCH | `/api/datasets/{id}/` | Read/update non-provenance metadata |
| POST | `/api/datasets/upload/` | Privately store and stream-inspect a labelled CSV |
| GET, POST | `/api/runs/` | List/queue configured research runs |
| GET, POST | `/api/cross-dataset-evaluations/` | List/queue source-trained, external-dataset evaluations |
| GET, POST, PATCH | `/api/cases/` | Create and manage multi-alert cases |
| GET, POST | `/api/case-events/` | Read case timeline and append analyst notes |
| GET, POST | `/api/case-evidence/` | List and privately upload case evidence |
| GET | `/api/case-evidence/{id}/download/` | Authorised private evidence download |
| GET, PATCH | `/api/alerts/` | Review and update model-generated alert records |
| GET, POST, PATCH | `/api/investigations/` | Create and update investigations |
| GET, POST | `/api/investigation-events/` | Read scoped timeline events and append analyst notes; events cannot be edited or deleted |
| GET | `/api/audit-events/` | Read audit history |
| GET | `/api/health/` | Public service health check |

In-app notifications are persisted per user and currently cover case creation/status/evidence, cross-dataset job queue/completion/failure, session revocation and verified subscription activation. The API allows users to list only their own notifications and change read state; notification content cannot be created or edited by clients. Email delivery is not enabled.

Session management returns only SHA-256 digests of session keys, never the raw Django session key. Session listing and revocation are restricted to the authenticated user; revoking another user’s session returns not found. The current session can be ended through logout.

Case evidence accepts PDF, PNG, JPEG, CSV, TXT and JSON files up to `MAX_EVIDENCE_ATTACHMENT_BYTES` (10 MiB by default). Files use the configured private Django storage backend, are never exposed through a public media URL, and are downloaded only through an owner-scoped authenticated endpoint. The API validates extension, declared content type, selected file signatures/text encoding, size and SHA-256. Evidence and case timeline records are append-only through the API; retention/deletion administration still requires a separately documented policy.

Queueing a cross-dataset evaluation requires an active, unexpired `researcher_monthly` subscription; administrators may bypass this gate. Safe GET access to existing results remains available to authorised research roles. This is the first enforced paid entitlement, not a complete plan matrix.

Cross-dataset evaluations use the separate `process_cross_dataset_evaluations` worker command. The first API release is intentionally strict: both source and target datasets must be approved and owned by the same workspace; target-column name, exact CSV column names and order, and reviewed class-label set must match. It does not perform feature or label mapping. The source dataset alone is used for fitting and threshold selection; the target dataset is reserved for external evaluation. The command verifies both private-file SHA-256 values and stores the trained model privately. Queue processing is separate from HTTP requests.

Only datasets with an administrator-approved research review can be queued. Basic CSV validation is not research approval. The original CSV is preserved and private. The model artifact is also stored privately; never expose joblib artifacts through a public static/media URL and only load artifacts from trusted storage.

## Alert and explanation interpretation

Alerts are created only from model predictions on the held-out test split of the labelled dataset. Each alert stores its original one-based data-row reference, predicted attack class, uncalibrated `1 - P(benign)` score, transparent severity band and top SHAP feature contributions. The score is not calibrated confidence, SHAP is not causal evidence, and severity bands are triage heuristics—not validated incident impact. At most 100 highest-scoring alerts are stored per run; truncation is recorded in the run summary. No raw feature values are copied into audit events.

No real benchmark metrics are claimed until a real, documented dataset is uploaded and processed. Synthetic fixtures in CI verify software behaviour only. The current split is stratified by row and does not establish duplicate-flow, capture-group or temporal independence. The application is not a live packet sensor and does not block traffic.

## Tests and migrations

```powershell
cd backend
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test
```

CI installs the ML runtime for backend worker tests, installs the optional SHAP package for real binary/multiclass explanation tests, runs Django checks/migrations/tests, and builds the React frontend.

## Production configuration

Set environment variables in the hosting platform. Use a newly generated, high-entropy `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=False`, and provide exact production hostnames in `DJANGO_ALLOWED_HOSTS`. Configure exact HTTPS origins for CORS and CSRF. For cross-site frontend/API hosting, use `SESSION_COOKIE_SAMESITE=None` and `CSRF_COOKIE_SAMESITE=None` only with HTTPS. Enable SSL redirect and HSTS only after the HTTPS proxy is correctly configured.

SQLite is the local default. PostgreSQL can be configured with `DB_ENGINE=postgres` and the `DB_*` variables. The deployed Vercel project serves the React frontend and Django API through Vercel's frontend and Python serverless-function runtimes; the production API and database health checks have been verified on the existing deployment. Keep Django settings, database credentials and the Vercel Blob token in the appropriate encrypted Vercel environment variables. The default local `MEDIA_ROOT` is private and non-served; production uploads and model artifacts must remain in private object storage. **Do not start `process_detection_runs --watch` or `validate_pending_datasets` inside a Vercel Function or during Django web-process startup.** Vercel Functions are request/job execution environments, not persistent worker processes. The repository now includes `.github/workflows/sentinelai-worker.yml`, a bounded GitHub Actions runner scheduled every 15 minutes and available for manual dispatch. It validates at most one pending private CSV and processes at most one approved research run per invocation. Vercel continues to host the React frontend and Django API; GitHub Actions is only the separate job runner. This is not a continuously running daemon, and it is not Railway.

Before the runner can access production data, add these secrets directly to the GitHub Actions environment named `SENTINELAI_DATABASE_URL`: `SENTINELAI_DATABASE_URL`, `DJANGO_SECRET_KEY`, and `BLOB_READ_WRITE_TOKEN`. The Blob token must be added to GitHub by the project owner; it is not copied automatically from Vercel. The workflow checks for missing secrets without printing their values and skips processing until all three exist. After configuring them, manually dispatch the workflow once and verify successful Neon/Blob access, dataset validation, queued-run execution and stored results. Until a successful run is observed, do not claim that automatic production queue processing is operational.
