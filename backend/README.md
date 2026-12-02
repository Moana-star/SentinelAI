# SentinelAI backend

Django REST Framework API. The first endpoint is a lightweight health check; detection, authentication roles, uploads, and persistence will be implemented in later stages.

## Local setup (Windows PowerShell)

From the repository root:

```powershell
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

Copy the root `.env.example` to a local `.env` only when configuring environment variables. Never commit real secrets.

SQLite is the initial local default. PostgreSQL can be configured with `DB_ENGINE=postgres` and the `DB_*` environment variables.
