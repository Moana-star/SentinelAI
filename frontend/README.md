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
- Detection-run queue records.
- Alert listing and analyst status updates.
- Investigation creation and status/outcome updates.
- Read-only audit history.

Actual model execution, SHAP explanations and measured model evaluation are not connected yet. The interface labels these boundaries rather than showing invented results. The upload inspector checks structure and target labels; it does not establish feature quality or leakage-free research data.

## Build

```powershell
npm run build
```

For a deployed frontend and API on different sites, configure the exact frontend origin in Django's `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`, enable credentialed CORS, and set both `SESSION_COOKIE_SAMESITE=None` and `CSRF_COOKIE_SAMESITE=None` with HTTPS and secure cookies. Do not use cross-site `SameSite=None` cookies without HTTPS.
