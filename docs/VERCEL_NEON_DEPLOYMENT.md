# SentinelAI deployment: Vercel + Neon

This deployment profile serves the React/Vite dashboard and Django REST API from one Vercel project. PostgreSQL is provided by Neon. It does not use Railway.

## Vercel project configuration

- Set the Vercel project **Root Directory** to the repository root (not `frontend/`).
- Keep the production branch as `main`.
- The root `vercel.json` builds `frontend/` and publishes `frontend/dist/`.
- Requests under `/api/` are rewritten to the Django Python Function at `api/index.py`.
- The frontend production build uses the same-origin API base `/api`, preserving Django session and CSRF cookie behaviour without cross-origin browser requests.

## Required environment variables

Configure these in Vercel for Production, Preview and Development as appropriate:

| Variable | Required value |
|---|---|
| `DJANGO_DEBUG` | `False` |
| `DJANGO_SECRET_KEY` | A newly generated, high-entropy secret; never commit it |
| `DJANGO_ALLOWED_HOSTS` | Exact production hostname(s), comma-separated |
| `DATABASE_URL` | Neon pooled PostgreSQL URL supplied by the Vercel-Neon integration |
| `CSRF_TRUSTED_ORIGINS` | Optional for same-origin use; include exact HTTPS origins if a custom domain is used |

The settings module also recognises `POSTGRES_URL` and `POSTGRES_PRISMA_URL` when `DATABASE_URL` is not present. Use Neon's pooled URL for application traffic. Use the direct/unpooled URL only for schema migrations and administrative database operations.

Do not paste database credentials or Django secrets into chat, source files, or GitHub.

## Database initialization

After connecting Neon and setting the production environment variables, run Django migrations and create the SentinelAI role groups using a trusted one-off management environment with the same code and direct Neon connection URL:

```powershell
cd backend
python manage.py migrate
python manage.py setup_sentinel_roles
python manage.py createsuperuser
```

Do not run migrations automatically on every serverless function cold start.

## Important operational boundary

This first Vercel API deployment profile does **not** make the ML worker a persistent process. Vercel Functions are request-scoped. The existing `process_detection_runs --watch` command must not be launched from the Django function. A later bounded queue processor must claim a limited number of jobs per invocation and be triggered by an authenticated Vercel Cron request, with execution limits and retry/idempotency behaviour tested.

The current Django `MEDIA_ROOT` is local filesystem storage. Vercel's function filesystem is not durable shared storage. Therefore, do not treat dataset uploads or saved model artifacts as production-persistent until the private object-storage adapter is implemented and configured. Neon stores metadata, not CSV/model files. No benchmark dataset or model metrics are included by this deployment.

## Local development

The frontend continues to use `http://localhost:8000/api` by default during local development. Run Vite from `frontend/` and Django from `backend/` as described in the backend README.
