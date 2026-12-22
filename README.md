# ClaimSense

End-to-end insurance claims triage copilot built with React, FastAPI, deterministic claim rules, retrieval, guardrails, and approval-gated MCP-style writes.

## Run

Generate data:

```powershell
.\.venv\Scripts\python.exe scripts\generate_claims_data.py --seed 42 --claims 60 --out data
```

Start API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.app.main:app --host 127.0.0.1 --port 8000
```

Start UI:

```powershell
cd web
npm.cmd install
npm.cmd run dev
```

Open the Vite URL, normally `http://localhost:5173`.

## Docker Compose

```powershell
Copy-Item .env.example .env
# Set OPENAI_API_KEY in .env
docker compose up --build
```

Services:
- UI: `http://localhost:5173`
- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- MCP: `http://localhost:8001/health`

## Test and evaluate

```powershell
.\.venv\Scripts\python.exe -m pytest api/tests
.\.venv\Scripts\python.exe eval\harness.py
```

Set `DATA_DIR` to regenerate and judge a different unseen seed.
