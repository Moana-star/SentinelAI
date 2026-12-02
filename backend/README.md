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
| POST | `/api/datasets/upload/` | Privately store and stream-inspect a labelled CSV |
| GET, POST | `/api/runs/` | List/queue configured research runs |
| GET, PATCH | `/api/alerts/` | Review and update model-generated alert records |
| GET, POST, PATCH | `/api/investigations/` | Create and update investigations |
| GET | `/api/audit-events/` | Read audit history |
| GET | `/api/health/` | Public service health check |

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

Set environment variables in the hosting platform; never commit production secrets. Production settings deliberately fail closed unless all of the following are configured:

- A newly generated high-entropy `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, and exact API hostnames in `DJANGO_ALLOWED_HOSTS`.
- PostgreSQL using `DB_ENGINE=postgres`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, and `DB_HOST`. SQLite is for local development and CI only.
- Exact HTTPS frontend origins in both `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`; do not use wildcard origins.
- HTTPS enabled at the hosting proxy, `DJANGO_SECURE_SSL_REDIRECT=True`, and at least one year of HSTS via `DJANGO_SECURE_HSTS_SECONDS=31536000`.
- For a frontend and API hosted on different sites, `SESSION_COOKIE_SAMESITE=None` and `CSRF_COOKIE_SAMESITE=None`. Secure cookies are mandatory in production.

The HTTPS proxy must correctly set `X-Forwarded-Proto` before Django trusts that header. Confirm this with the chosen host before enabling the redirect, otherwise a proxy misconfiguration can create redirect loops.

The default `MEDIA_ROOT` is private local storage for development only. Production must provide durable private object storage shared by the web and worker processes; do not deploy uploads or model artifacts to an ephemeral application filesystem or expose them through public static/media URLs. The current repository does not yet configure a cloud object-storage provider, so this requirement must be completed and tested before production deployment. Vercel is intended for the frontend only; run Django and the worker on Python-compatible infrastructure.
