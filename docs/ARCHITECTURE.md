# SentinelAI System Architecture

## 1. Architectural overview

The application separates the web interface, API, persisted application records, and machine-learning research pipeline.

```text
┌──────────────────────────┐
│ React analyst dashboard  │
│ JavaScript + Recharts    │
└────────────┬─────────────┘
             │ HTTPS / JSON
┌────────────▼─────────────┐
│ Django REST Framework    │
│ Authentication / API     │
└──────┬─────────────┬─────┘
       │             │
┌──────▼──────┐ ┌────▼─────────────────┐
│ PostgreSQL  │ │ Application services │
│ users,      │ │ uploads, detection,  │
│ alerts,     │ │ investigations,      │
│ audit data  │ │ evaluation reports   │
└─────────────┘ └──────────┬───────────┘
                           │
                  ┌────────▼─────────┐
                  │ ML inference     │
                  │ versioned model  │
                  │ preprocessing    │
                  │ SHAP explanation │
                  └──────────────────┘

Separate research workflow:
dataset → validation/preparation → training → evaluation
       → approved model artifact + metadata → inference service
```

## 2. Frontend

React provides the analyst-facing interface:
- overview dashboard;
- dataset upload and validation;
- detection results;
- alert details and investigation;
- model explanation;
- evaluation reports;
- audit history.

The frontend communicates with Django through versioned JSON API endpoints. It must not contain model secrets or database credentials.

## 3. Backend

Django REST Framework handles:
- CSRF-protected session authentication and server-side group-based role permissions;
- private CSV upload, streaming structural inspection, checksum and dataset metadata;
- persisted detection-run queue records (execution worker not connected yet);
- alert and investigation records with analyst status updates;
- model metadata and evaluation reports;
- append-only application audit events exposed through a read-only API.

Proposed Django application boundaries:
- accounts
- datasets
- detection
- alerts
- investigations
- explainability
- evaluation
- audit

The final app layout may be adjusted as implementation requirements become clearer.

## 4. Machine-learning boundary

Training and large evaluation jobs run as explicit research or management commands, not inside ordinary web requests. The API loads a saved, versioned inference pipeline. Each prediction record should retain the model version and relevant run metadata so that results can be traced.

SHAP explanations should be generated only for supported model and input combinations. Expensive explanation work may need batching or background processing.

## 5. Data storage

PostgreSQL stores users, dataset metadata, detection runs, alerts, investigations and audit records. Source CSVs and model artifacts are stored separately through Django's storage abstraction. Local development uses a private filesystem directory; production requires a private S3-compatible object bucket shared by the API and worker. The API does not expose public media URLs: source CSV download is streamed through an authenticated Administrator/Security Analyst endpoint with no-store cache headers. Bucket public access must be blocked, access limited to a least-privilege service identity, and retention/backups configured to institutional policy.

Do not store raw network data longer than required by the documented research and operational purpose.

## 6. Security controls

- Use Django password hashing and secure authentication practices.
- Enforce role permissions on the server, not only in the UI.
- Validate file size, extension, content, and schema.
- Never execute uploaded files.
- Keep secrets in environment variables.
- Restrict CORS and allowed hosts for deployment.
- Apply rate limits and safe error handling.
- Record security-relevant actions in an audit trail.
- Use HTTPS in deployment and restrict database access.
- Back up required application data securely.

## 7. Reliability and performance

The API should process bounded batches and avoid loading arbitrarily large files into memory. Model inference and explanation timings should be measured separately. Long-running uploads or evaluation tasks may be moved to a background worker after the MVP demonstrates a need.

## 8. Deployment

The planned deployment separates the React frontend from the Django API. The frontend may be hosted on Vercel; the backend requires a Python-compatible host and a managed PostgreSQL service. Deployment choices will be made after local tests and resource requirements are known.
