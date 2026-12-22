from typing import Literal
from pydantic import BaseModel, Field

Decision = Literal["COVERED", "NOT_COVERED", "NEEDS_INFO", "REFER_SIU"]

class ClauseHit(BaseModel):
    clause_id: str
    title: str
    text: str
    score: float

class TriageResult(BaseModel):
    claim_id: str
    decision: Decision
    payout_amount: int
    primary_clause: str
    cited_clauses: list[str]
    missing_documents: list[str] = Field(default_factory=list)
    fraud_indicators: list[Literal["a", "b", "c"]] = Field(default_factory=list)
    rationale: str
    status: Literal["awaiting_approval", "recorded", "rejected", "referred", "info_requested", "halted"]
    stop_reason: str | None = None
    thread_id: str
    tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: int = 0

class ApprovalIn(BaseModel):
    approve: bool
    reviewer: str
    note: str = ""
    payout_override: int | None = None

class GuardResult(BaseModel):
    allowed: bool
    text: str
    codes: list[str]
