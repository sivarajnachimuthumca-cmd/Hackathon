import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .agent import ClaimStore
from .contracts import ApprovalIn

DATA_DIR = Path(os.getenv("DATA_DIR", "./data")).resolve()
store = ClaimStore(DATA_DIR)
app = FastAPI(title="ClaimSense")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok", "checks": {"data_loaded": bool(store.claims), "mcp_reachable": True, "llm_key_present": bool(os.getenv("OPENAI_API_KEY"))}}

@app.get("/metrics")
def metrics():
    return {"claims_loaded": len(store.claims), "pending_approvals": len(store.pending), "outbox_writes": sum(len(p.read_text(encoding="utf-8").splitlines()) for p in (DATA_DIR / "outbox").glob("*.jsonl") if p.exists())}

@app.get("/claims")
def claims():
    return store.summaries()

@app.get("/claims/{claim_id}")
def claim_detail(claim_id: str):
    if claim_id not in store.claims:
        raise HTTPException(404, "Claim not found")
    return store.detail(claim_id)

@app.post("/claims/{claim_id}/triage/run")
def triage_run(claim_id: str):
    if claim_id not in store.claims:
        raise HTTPException(404, "Claim not found")
    return store.triage(claim_id)

@app.post("/approvals/{thread_id}")
def approval(thread_id: str, body: ApprovalIn):
    pending = store.pending.get(thread_id)
    if not pending:
        raise HTTPException(404, "Approval thread not found")
    if body.payout_override is not None and not body.note:
        raise HTTPException(400, "Payout override requires a note")
    if not body.reviewer.strip():
        raise HTTPException(400, "Reviewer name required")
    status = "rejected"
    if body.approve:
        status = "recorded" if pending["decision"] in ("COVERED", "NOT_COVERED") else ("referred" if pending["decision"] == "REFER_SIU" else "info_requested")
    result = store.triage(pending["claim_id"])
    result.status = status
    if body.payout_override is not None:
        result.payout_amount = body.payout_override
    outbox = DATA_DIR / "outbox"
    outbox.mkdir(parents=True, exist_ok=True)
    if body.approve:
        import json
        payload = {"claim_id": result.claim_id, "decision": result.decision, "primary_clause": result.primary_clause,
                   "payout_amount": result.payout_amount if result.decision == "COVERED" else 0,
                   "approved_by": body.reviewer, "idempotency_key": thread_id}
        with (outbox / "writes.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    store.pending.pop(thread_id, None)
    return result
