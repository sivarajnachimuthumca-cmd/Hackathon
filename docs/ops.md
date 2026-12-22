# Operations and Rollback

## Run

```powershell
python scripts/generate_claims_data.py --seed 42 --claims 60 --out data
docker compose up --build
```

## Rollback

1. Stop the stack with `docker compose down`.
2. Restore the previous tagged image or commit.
3. Remove newly generated outbox entries if a test run wrote data.
4. Restart with `docker compose up --build`.

## Health

- API: `http://localhost:8000/health`
- Swagger: `http://localhost:8000/docs`
- MCP: `http://localhost:8001/health`
- UI: `http://localhost:5173`
