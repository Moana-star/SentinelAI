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
- persisted detection-run queue records; a separate Django management-command worker exists, but automatic production queue execution is not yet connected to a verified scheduler/job runner;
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

Training and large evaluation jobs run as explicit research or management commands, not inside ordinary web requests. The Django API persists queued work; the `process_detection_runs` management command claims and processes approved runs outside HTTP requests. A bounded GitHub Actions runner (`.github/workflows/sentinelai-worker.yml`) is scheduled every 15 minutes to validate at most one pending dataset and process at most one approved run per invocation. It requires the production Neon URL, Django secret and Vercel Blob token in the GitHub environment named `SENTINELAI_DATABASE_URL`. Until those secrets are configured and a manual production run succeeds, the runner is present but not operationally verified. GitHub Actions provides scheduled job execution; Vercel continues to host the frontend and Django API. No Railway service is used.

The GitHub Actions benchmark workflows acquire pinned CICIDS2017 and UNSW-NB15 source files, inspect them, run controlled experiments, and store provenance/model artifacts as temporary workflow artifacts. Those workflows are research CI jobs; they are not the production workspace's queued detection worker.

SHAP explanations are generated only for supported model and input combinations and are bounded to avoid unbounded request-time work.

## 5. Data storage

Neon PostgreSQL stores users, dataset metadata, detection runs, alerts, investigations, model versions and audit records. Production dataset uploads and model artifacts use private Vercel Blob storage; the browser must never receive a public object URL or an unrestricted storage token. The upload/finalize/download and worker-access round trips still require end-to-end production verification, including owner isolation, retention and recovery.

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

The current project is linked to Vercel. React is built as the frontend and Django is exposed through Vercel Python serverless functions; Neon PostgreSQL is the relational database and Vercel Blob is the private file store. The latest research-platform code is merged to `main` and has a READY Vercel preview build. The public production alias still serves the earlier deployment because the Vercel Hobby deployment quota was reached; a proper production deployment must be completed after the quota reset or plan limit is resolved.

Vercel Functions do not provide a persistent process for `process_detection_runs --watch` or `validate_pending_datasets`. The bounded GitHub Actions runner is the current Vercel-compatible companion job runner; it still needs the required GitHub environment secrets and a successful production execution. GitHub Actions run history provides execution logs, while a live application heartbeat and automatic stale-run recovery still require verification. Do not run a worker inside an HTTP function or web-process startup hook. Railway is not part of this project.
