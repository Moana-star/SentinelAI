# SentinelAI backend

Django REST Framework API. The first endpoint is a lightweight health check; detection, authentication roles, uploads, and persistence will be implemented in later stages.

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
python manage.py runserver
```

Open `http://127.0.0.1:8000/api/health/`.

Run tests:

```powershell
python manage.py test
```

The root `.env.example` is configured for local development. Never commit a real `.env` file or production credentials.

## Production configuration

Set environment variables in the hosting platform. Use a newly generated, high-entropy `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=False`, and provide exact comma-separated production hostnames in `DJANGO_ALLOWED_HOSTS`. Configure `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` with the exact HTTPS frontend origin. Enable `DJANGO_SECURE_SSL_REDIRECT=True` only after confirming the host's HTTPS proxy headers are configured. Enable HSTS only after HTTPS is stable.

Production startup intentionally fails if `DJANGO_SECRET_KEY` is missing while debug mode is disabled.

SQLite is the initial local default. PostgreSQL can be configured with `DB_ENGINE=postgres` and the `DB_*` environment variables.
