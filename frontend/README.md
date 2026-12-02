# SentinelAI frontend

React dashboard built with Vite.

## Local setup

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://127.0.0.1:5173`).

The dashboard checks the Django health endpoint at `http://127.0.0.1:8000/api/health/`. Set `VITE_API_BASE_URL` in a local frontend environment file if the API runs elsewhere.

```powershell
npm run build
```

The current screens are an application shell and honest empty states. They do not display invented traffic counts, trained model results, or security alerts.
