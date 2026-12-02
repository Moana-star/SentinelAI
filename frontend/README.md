# SentinelAI frontend

React + Vite analyst interface. The frontend uses Django session authentication with CSRF protection and credentialed API requests.

## Local setup (Windows PowerShell)

From the repository root, in one terminal:

```powershell
Copy-Item .env.example .env
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
pip install -e "ml[explain]"
cd backend
python manage.py migrate
python manage.py setup_sentinel_roles
python manage.py createsuperuser
python manage.py runserver
```

In a second terminal, from the repository root:

```powershell
Copy-Item frontend/.env.example frontend/.env.local
cd frontend
npm install
npm run dev
```

Open the Vite URL, normally `http://localhost:5173`, and sign in with the Django superuser or a user assigned to the `Administrator` or `Security Analyst` group.

The local API URL is `http://localhost:8000/api`. Keep the browser and API hostnames consistent as `localhost`; do not mix `localhost` and `127.0.0.1` for session-cookie development.

## Connected workflows

- Authenticated session login/logout with CSRF token handling.
- Database-backed overview counts.
- Private labelled-CSV upload, structural inspection and dataset registry.
- Configured research-run queue with provenance and exact feature-review decisions.
- A separate Django worker that trains/evaluates approved CSVs, persists private model artifacts and generates held-out test-split predictions.
- Bounded SHAP explanations for stored model alerts and a sampled feature-importance view.
- Measured model-evaluation results from completed runs.
- Alert listing and analyst status updates.
- Investigation creation and status/outcome updates.
- Read-only audit history.

The API only queues work; start the separate worker with `python manage.py process_detection_runs --max-runs 1` from the backend directory. Install `ml[explain]` in the same Python environment. Explainability and evaluation screens remain empty until a real, research-approved labelled CSV has been processed. The upload inspector reports schema-risk flags but does not prove that a dataset is leakage-free.

## Build

```powershell
npm run build
```

For a deployed frontend and API on different sites, configure the exact frontend origin in Django's `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`, enable credentialed CORS, and set both `SESSION_COOKIE_SAMESITE=None` and `CSRF_COOKIE_SAMESITE=None` with HTTPS and secure cookies. Do not use cross-site `SameSite=None` cookies without HTTPS.
