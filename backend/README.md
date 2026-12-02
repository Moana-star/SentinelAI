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
```

The command claims queued work, verifies that the dataset is still research-approved and that its stored SHA-256 matches the approved record, runs the reproducible ML experiment, writes the fitted model to private Django file storage, generates bounded SHAP explanations, and stores alerts only for model-flagged records in the held-out test partition.

To keep a worker polling for queued work:

```powershell
python manage.py process_detection_runs --watch --poll-interval 5
```

Use one worker with SQLite for local development. For multiple concurrent workers in production, use PostgreSQL and a durable shared private file/object storage backend. The worker uses database row locking where supported. Run the worker as a separate process/service; do not start it in Django web-process startup hooks.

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
| GET | `/api/datasets/` | List registered datasets |
| GET, PATCH | `/api/datasets/{id}/` | Read/update non-provenance metadata |
| POST | `/api/datasets/upload/` | Privately store and stream-inspect a labelled CSV |\n| GET | `/api/datasets/{id}/download/` | Stream the original CSV to an authenticated Administrator or Security Analyst |
| GET, POST | `/api/runs/` | List/queue configured research runs |
| GET, PATCH | `/api/alerts/` | Review and update model-generated alert records |
| GET, POST, PATCH | `/api/investigations/` | Create and update investigations |
| GET | `/api/audit-events/` | Read audit history |
| GET | `/api/health/` | Public service health check |

Only datasets with an administrator-approved research review can be queued. Basic CSV validation is not research approval. The original CSV is preserved in private storage. The download endpoint streams it only to authenticated Administrator and Security Analyst roles, with private/no-store cache headers and attachment content disposition. Research Evaluators and anonymous users cannot download source files. The API serializer exposes only the storage key, not a public URL. The model artifact is also stored privately; never expose joblib artifacts through a public static/media URL and only load artifacts from trusted storage.

### Private object storage

Local development uses a private filesystem directory. Production refuses to start unless `STORAGE_BACKEND=s3` is selected and a bucket name and region are configured. The implementation uses `django-storages` with its S3-compatible backend, supporting AWS S3 and compatible object stores when the correct endpoint and region are supplied.

Configure these values in the API **and worker** environments:
- `STORAGE_BACKEND=s3`
- `AWS_STORAGE_BUCKET_NAME` and `AWS_S3_REGION_NAME`
- `AWS_S3_ENDPOINT_URL` for non-AWS S3-compatible providers
- Either both `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, or a supported workload/instance IAM role.

The bucket must have public access blocked, no public-read ACL or public website hosting, and a least-privilege service identity limited to the SentinelAI private object prefix. The application stores objects under `sentinelai-private/`, disables overwrite, uses private ACL defaults and signs any storage-generated URL for five minutes. Do not add a public bucket policy. Configure provider-side encryption, versioning, lifecycle/retention and backups according to the institution's approved data policy. Use HTTPS endpoints. The API and worker must share the same bucket and access policy.

The code configures private storage; it does not create the bucket, IAM identity, bucket policy, encryption policy, backups or provider account. Those must be configured and verified in the hosting provider before production. Never put storage credentials in GitHub, frontend variables or this chat.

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

## Container deployment

Build the production image from the repository root (the Docker build context must include both `backend/` and `ml/`):

```powershell
docker build -f backend/Dockerfile -t sentinelai-api .
```

Run the same image as two separate services with the same environment, PostgreSQL database and private object-storage bucket:

- **Web service start command:** `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
- **Worker service start command:** `python manage.py process_detection_runs --watch --poll-interval 5`

Set the service working directory to `/app/backend` inside the image. Run database migrations as a controlled release/pre-deploy step, not concurrently in every web or worker process. Configure the platform's HTTPS proxy headers correctly. Do not run the worker in the web process. The CI pipeline builds this image to catch container dependency and packaging errors.

## Production configuration

Set environment variables in the hosting platform; never commit production secrets. Production settings deliberately fail closed unless all of the following are configured:

- A newly generated high-entropy `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, and exact API hostnames in `DJANGO_ALLOWED_HOSTS`.
- PostgreSQL using `DB_ENGINE=postgres`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, and `DB_HOST`. SQLite is for local development and CI only.
- Exact HTTPS frontend origins in both `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`; do not use wildcard origins.
- HTTPS enabled at the hosting proxy, `DJANGO_SECURE_SSL_REDIRECT=True`, and at least one year of HSTS via `DJANGO_SECURE_HSTS_SECONDS=31536000`.
- For a frontend and API hosted on different sites, `SESSION_COOKIE_SAMESITE=None` and `CSRF_COOKIE_SAMESITE=None`. Secure cookies are mandatory in production.

The HTTPS proxy must correctly set `X-Forwarded-Proto` before Django trusts that header. Confirm this with the chosen host before enabling the redirect, otherwise a proxy misconfiguration can create redirect loops.

Production now requires the S3-compatible private storage backend described above. Local filesystem storage remains for development only. After configuring the bucket and credentials, run this smoke check in both the API and worker environments:\n\n```powershell\npython manage.py check_private_storage\n```\n\nThe command writes a uniquely named temporary object, reads it back, verifies its content, confirms the generated URL is signed, and deletes the object. It checks connectivity and application-level access, but it cannot prove the provider's bucket-wide public-access block, encryption-at-rest policy, backup schedule or retention configuration; verify those independently in the provider console. Vercel is intended for the frontend only; run Django and the worker on Python-compatible infrastructure.
