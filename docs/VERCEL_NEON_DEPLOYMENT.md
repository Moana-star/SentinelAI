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
| `BLOB_READ_WRITE_TOKEN` | Injected by the connected private Vercel Blob store |
| `CSRF_TRUSTED_ORIGINS` | Optional for same-origin use; include exact HTTPS origins if a custom domain is used |

The settings module also recognises `POSTGRES_URL` and `POSTGRES_PRISMA_URL` when `DATABASE_URL` is not present. Use Neon's pooled URL for application traffic. Use the direct/unpooled URL only for schema migrations and administrative database operations.

Do not paste database credentials, Blob tokens, or Django secrets into chat, source files, or GitHub. Never expose the Blob token through a Vite `VITE_*` variable.

## Private dataset and model storage

The production Django default storage backend is `api.storage.VercelPrivateBlobStorage`.
It uses Vercel's official Python Blob SDK with `access="private"`. Dataset CSVs
and model artifacts are stored as private Blob pathnames in Django's
`FileField` columns. The backend intentionally refuses to produce public
file URLs. A future download endpoint must authenticate the request and
authorize access to the specific dataset/run before streaming the private
object through Django.

Local development continues to use Django FileSystemStorage unless
`USE_VERCEL_BLOB=true` and a valid Blob token are configured. On Vercel,
missing Blob credentials cause startup to fail rather than silently writing
to ephemeral local disk.

## Upload size on Vercel

The existing multipart Django upload endpoint is capped at 4 MiB in Vercel
deployments because Vercel Functions have a 4.5 MB request-body limit. This
is a conservative cap, not a claim that large research datasets fit through
the function. A separate authenticated direct-to-Blob multipart upload flow
is required before supporting larger CICIDS2017 or other research CSV files.

## Database initialization

After connecting Neon and setting the production environment variables, run Django migrations and create the SentinelAI role groups using a trusted one-off management environment with the same code and direct Neon connection URL:

```powershell
cd backend
python manage.py migrate
python manage.py setup_sentinel_roles
python manage.py createsuperuser
```

Do not run migrations automatically on every serverless function cold start.

## Serverless execution

Do not run `process_detection_runs --watch` inside a Vercel Function.
Vercel Functions are request-scoped. The existing worker command must not be
launched from the Django function. ML training and SHAP need a bounded,
resumable execution mechanism with explicit time and memory limits and tested
retry/idempotency behaviour.

## Research integrity

No detection metrics, false-positive reductions, model quality, or resource
efficiency claims should be reported until a documented dataset has been
uploaded, reviewed, processed, and evaluated using the committed experiment
protocol.


## Large CSV uploads

The dashboard uses Vercel Blob client uploads with multipart transfer. The browser
sends file bytes directly to the private Blob store; they do not pass through
the Django Function or its 4.5 MB request-body ceiling. The Node upload-token
Function at `api/dataset-upload.js` checks the same-origin request, forwards
the session cookie to Django's session-status endpoint, and only issues a
private upload token to an authenticated Administrator or Security Analyst.
The token restricts uploads to CSV-compatible content types, a 2 GiB maximum,
a server-generated per-user pathname and a random suffix. The master Blob
read-write token is never returned to the browser.

After transfer, the browser submits the Blob pathname to
`/api/datasets/finalize-client-upload/`. Django checks that the pathname is
under the authenticated user's upload prefix and verifies the private object
exists and is within the configured size limit before registering a dataset.
The dataset is deliberately created with validation state `pending`: a
successful transfer is not treated as successful CSV validation. The
`validate_pending_datasets` management command now streams the private Blob
to temporary disk, enforces the configured size limit, checks the registered
byte count, calculates SHA-256, inspects CSV structure/target labels, counts
rows and features, and records a feature-schema audit. Only a dataset passing
basic checks moves to `validated`; this does not grant research approval.
Run it as a bounded one-shot job in a trusted worker environment, never inside
a Vercel request. Automated scheduling and live Blob/Neon integration testing
remain outstanding.

Set `MAX_DATASET_FILE_BYTES` to the maximum accepted file size in bytes.
The client upload token currently enforces a 2 GiB maximum; change both limits
together if the research dataset policy changes. Multipart upload operations
may incur Blob usage charges.
