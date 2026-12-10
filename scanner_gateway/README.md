# SentinelAI private malware-scanner gateway

This container exposes a small authenticated HTTPS-facing API for SentinelAI's Vercel-hosted Django backend. It talks to ClamAV over the private Docker network; **the ClamAV daemon port is never published to the internet**.

## Local smoke test

1. Generate a long random bearer token and set it in your shell as `SCANNER_API_TOKEN`.
2. Run `docker compose -f docker-compose.scanner.yml up --build`.
3. Wait for the ClamAV health check and virus database initialization.
4. Call `http://127.0.0.1:8080/healthz` locally.
5. Send a benign file to `/scan` with `Authorization: Bearer $SCANNER_API_TOKEN`; it should return `clean`.
6. Send the harmless EICAR antivirus test signature; it should return `infected`.

Do not use real malware samples for acceptance testing. Do not publish port 3310.

## Vercel connection

Deploy this gateway as a private container service with HTTPS termination and a strong secret `SCANNER_API_TOKEN`. Only expose the gateway route, never the ClamAV daemon. Configure these variables on the SentinelAI Vercel project **Preview** environment:

- `EVIDENCE_SCANNER_URL=https://<your-private-gateway-host>/`
- `EVIDENCE_SCANNER_TOKEN=<same bearer token>`
- `EVIDENCE_CLAMAV_TIMEOUT_SECONDS=8`

The gateway must be reachable from Vercel's serverless runtime. Apply the hosting provider's ingress restrictions where supported and rotate the bearer token if exposure is suspected. Vercel itself hosts the application and API; a persistent ClamAV daemon is not suitable for a Vercel Function.

After configuring the Preview variables, redeploy the preview and run:

```bash
cd backend
python manage.py verify_evidence_scanner
```

The management command checks a benign sample and the EICAR test signature without creating evidence records or persisting either sample.
