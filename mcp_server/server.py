import json
import os
import threading
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException

DATA_DIR = Path(os.getenv("DATA_DIR", "./data")).resolve()
READ_TOKEN = os.getenv("MCP_READ_TOKEN", "read-demo")
DECIDE_TOKEN = os.getenv("MCP_DECIDE_TOKEN", "decide-demo")
app = FastAPI(title="ClaimSense MCP")
lock = threading.Lock()

@app.get("/health")
def health():
    return {"status": "ok", "data_loaded": (DATA_DIR / "claims.json").exists()}

@app.get("/claims")
def list_claims(authorization: str = Header(default="")):
    _scope(authorization, READ_TOKEN)
    claims = json.loads((DATA_DIR / "claims.json").read_text(encoding="utf-8"))
    return [{"claim_id": c["claim_id"], "product": c["product"], "claim_type": c["claim_type"], "claimed_amount": c.get("claimed_amount", 0)} for c in claims]

@app.get("/claims/{claim_id}")
def get_claim(claim_id: str, authorization: str = Header(default="")):
    _scope(authorization, READ_TOKEN)
    claims = json.loads((DATA_DIR / "claims.json").read_text(encoding="utf-8"))
    claim = next((c for c in claims if c["claim_id"] == claim_id), None)
    if claim is None:
        raise HTTPException(404, "Claim not found")
    return claim

@app.post("/writes/{tool}")
def write_tool(tool: str, payload: dict, authorization: str = Header(default="")):
    if tool in ("record_decision", "issue_payout"):
        _scope(authorization, DECIDE_TOKEN)
    else:
        _scope(authorization, READ_TOKEN)
    if tool not in {"record_decision", "issue_payout", "request_documents", "refer_to_siu"}:
        raise HTTPException(404, "Unknown write tool")
    key = payload.get("idempotency_key")
    if not key:
        raise HTTPException(400, "idempotency_key required")
    outbox = DATA_DIR / "outbox"
    outbox.mkdir(parents=True, exist_ok=True)
    with lock:
        for path in outbox.glob("*.jsonl"):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line and json.loads(line).get("idempotency_key") == key:
                    return {"status": "already_written", "idempotency_key": key}
        record = {"tool": tool, **payload}
        with (outbox / "writes.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"status": "written", "idempotency_key": key}

def _scope(authorization: str, expected: str):
    token = authorization.removeprefix("Bearer ").strip()
    if token != expected:
        raise HTTPException(403, "Bearer token lacks the required scope")
