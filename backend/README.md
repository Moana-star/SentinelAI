# SentinelAI backend

Django REST Framework API for SentinelAI. The backend now includes database-backed dataset records, queued detection-run records, alerts, investigations, role-protected overview data and an append-only audit-event API.

**Important boundary:** creating a detection run currently records a queued research job. It does not yet execute the ML model. Real model execution will be connected after the dataset-specific experiment pipeline and versioned inference artifact are ready.

## Local setup (Windows PowerShell)

From the repository root:

```powershell
Copy-Item .env.example .env
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py setup_sentinel_roles
python manage.py createsuperuser
python manage.py runserver
```

Open:
- Health: `http://127.0.0.1:8000/api/health/`
- API overview: `http://127.0.0.1:8000/api/overview/`
- Django admin: `http://127.0.0.1:8000/admin/`

Sign in with a superuser or assign a user to one of the role groups in Django admin. The `setup_sentinel_roles` command creates:
- `Administrator`
- `Security Analyst`
- `Research Evaluator`

Django staff and superusers have administrator-level access. Security Analysts and Administrators can create and update datasets, detection-run records, alerts and investigations. Research Evaluators can read the overview and audit history but cannot mutate analyst workflows. Audit events are read-only through the API.

## API endpoints

Session endpoints: `GET /api/auth/csrf/` initialises the CSRF cookie, `GET /api/auth/session/` returns the current session identity, `POST /api/auth/login/` signs in with username/password and CSRF protection, and `POST /api/auth/logout/` ends the authenticated session. The frontend sends cookies with credentialed requests. In local development, the browser origin must be listed in `CSRF_TRUSTED_ORIGINS` (the root `.env.example` includes `http://localhost:5173`).

All workflow endpoints except health, CSRF initialisation, session status and login require an authenticated user with an allowed role.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/overview/` | Persisted dashboard counts |
| GET | `/api/datasets/` | List registered datasets |
| GET, PATCH | `/api/datasets/{id}/` | Read/update non-provenance metadata |
| POST | `/api/datasets/upload/` | Privately store and stream-inspect a labelled CSV (50 MB default limit) |
| GET, POST | `/api/runs/` | List/queue detection-run records |
| GET, PATCH | `/api/alerts/` | Review and update model-generated alert records |
| GET, POST, PATCH | `/api/investigations/` | Create and update investigations |
| GET | `/api/audit-events/` | Read audit history |
| GET | `/api/health/` | Public service health check |

CSV upload stores the original file under a private, non-served media directory and computes a SHA-256 checksum while streaming. The upload inspector checks UTF-8 CSV structure, duplicate/blank headers, target-column presence, malformed rows, missing target labels and class counts without loading the entire file into memory. A “validated” status means only that these basic structural/label checks passed. An authorised administrator must separately review feature semantics, duplicates, capture/time leakage and the research split, then set the dataset to “research approved” in Django admin. Follow [the dataset research-approval checklist](../docs/DATASET_REVIEW_CHECKLIST.md). That status change is audited. Detection runs cannot be queued against datasets that have not received this separate research approval. Detection runs are queued records only; background execution and inference integration remain future work. Analysts cannot manually create alert records; alerts will be written only by the trusted inference service after real model predictions are connected.

## Tests and migration checks

```powershell
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test
```

The CI workflow checks migration state, applies migrations, runs Django tests and production security checks, builds the React frontend, and runs ML tests.

## Production configuration

Set environment variables in the hosting platform. Use a newly generated, high-entropy `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=False`, and provide exact comma-separated production hostnames in `DJANGO_ALLOWED_HOSTS`. Configure `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` with the exact HTTPS frontend origin. For cross-site frontend/API hosting, set `SESSION_COOKIE_SAMESITE=None` and `CSRF_COOKIE_SAMESITE=None` only with HTTPS; credentialed CORS is enabled. Enable `DJANGO_SECURE_SSL_REDIRECT=True` only after confirming the host's HTTPS proxy headers are configured. Enable HSTS only after HTTPS is stable.

Production startup intentionally fails if `DJANGO_SECRET_KEY` is missing while debug mode is disabled.

SQLite is the initial local default. PostgreSQL can be configured with `DB_ENGINE=postgres` and the `DB_*` environment variables.
