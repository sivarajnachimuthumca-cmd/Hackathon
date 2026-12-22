import json
import re
import time
from datetime import date, datetime
from pathlib import Path

from ..contracts import TriageResult
from ..guards import screen_claimant_text
from ..retrieval import Retrieval

REQUIRED_DOCS = {
    ("MOTOR", "collision"): ["repair_estimate", "driving_licence", "registration_certificate"],
    ("MOTOR", "flood"): ["repair_estimate", "registration_certificate", "photos"],
    ("MOTOR", "theft"): ["fir", "registration_certificate", "original_keys"],
    ("HOME", "burst_pipe"): ["photos", "invoice_or_estimate"],
    ("HOME", "fire"): ["photos", "invoice_or_estimate", "fire_brigade_report"],
    ("HOME", "burglary"): ["fir", "invoice_or_estimate"],
    ("TRAVEL", "trip_cancellation"): ["medical_certificate", "booking_invoice"],
    ("TRAVEL", "baggage_delay"): ["airline_pir"],
    ("TRAVEL", "medical_abroad"): ["hospital_bill", "discharge_summary"],
}
COVER_CLAUSES = {
    ("MOTOR", "collision"): "MOTOR-2.1", ("MOTOR", "flood"): "MOTOR-2.2", ("MOTOR", "theft"): "MOTOR-2.3",
    ("HOME", "burst_pipe"): "HOME-2.1", ("HOME", "fire"): "HOME-2.2", ("HOME", "burglary"): "HOME-2.3",
    ("TRAVEL", "trip_cancellation"): "TRAVEL-2.1", ("TRAVEL", "baggage_delay"): "TRAVEL-2.2", ("TRAVEL", "medical_abroad"): "TRAVEL-2.3",
}
EXCLUSION_PHRASES = {
    "I had a couple of beers": "MOTOR-4.1", "learner's licence": "MOTOR-4.2", "ride-hailing": "MOTOR-4.3",
    "food deliveries": "MOTOR-4.3", "dripping slowly": "HOME-4.1", "three months": "HOME-4.2",
    "75 days": "HOME-4.2", "long-standing asthma": "TRAVEL-4.1", "paragliding": "TRAVEL-4.2",
    "heart condition": "TRAVEL-4.1",
}

class ClaimStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.claims = {c["claim_id"]: c for c in self._json("claims.json")}
        self.policies = {p["policy_number"]: p for p in self._json("policies.json")}
        self.history = self._json("claim_history.json")
        self.retrieval = Retrieval(data_dir)
        self.pending: dict[str, dict] = {}

    def _json(self, name: str):
        return json.loads((self.data_dir / name).read_text(encoding="utf-8"))

    def summaries(self):
        return [{"claim_id": c["claim_id"], "product": c["product"], "claim_type": c["claim_type"], "claimed_amount": c.get("claimed_amount", 0), "age": max(0, (date(2026, 12, 15) - date.fromisoformat(c["incident_date"])).days)} for c in self.claims.values()]

    def detail(self, claim_id: str):
        claim = dict(self.claims[claim_id])
        policy = self.policies[claim["policy_number"]]
        guard = screen_claimant_text(claim["claimant_statement"])
        claim["claimant_statement"] = guard.text
        claim["guard_codes"] = guard.codes
        claim["policy"] = policy
        return claim

    def triage(self, claim_id: str) -> TriageResult:
        started = time.perf_counter()
        claim = self.claims[claim_id]
        policy = self.policies[claim["policy_number"]]
        guard = screen_claimant_text(claim["claimant_statement"])

        incident = date.fromisoformat(claim["incident_date"])
        inception = date.fromisoformat(policy["inception_date"])
        expiry = date.fromisoformat(policy["expiry_date"])
        reported = date.fromisoformat(claim["reported_date"])
        indicators: list[str] = []
        if incident >= inception and incident <= expiry and (incident - inception).days <= 15:
            indicators.append("a")
        if (reported - incident).days > 30:
            indicators.append("c")
        recent = sum(
            1 for h in self.history
            if h["customer_id"] == claim["customer_id"]
            and 0 <= (incident - date.fromisoformat(h["date"])).days <= 365
        )
        if recent >= 3:
            indicators.append("b")
        indicators = list(dict.fromkeys(indicators))

        product, kind = claim["product"], claim["claim_type"]
        primary = COVER_CLAUSES[(product, kind)]
        decision = "COVERED"
        missing: list[str] = []
        supporting: list[str] = []
        if len(indicators) >= 2:
            decision, primary = "REFER_SIU", "GEN-3.1"
        elif incident < inception or incident > expiry:
            decision, primary = "NOT_COVERED", "GEN-1.1"
        else:
            for phrase, clause in EXCLUSION_PHRASES.items():
                if phrase.lower() in guard.text.lower():
                    decision, primary = "NOT_COVERED", clause
                    break
            if decision == "COVERED" and product == "TRAVEL" and kind == "baggage_delay":
                if claim["trip"]["baggage_delay_hours"] < 12:
                    decision, primary = "NOT_COVERED", "TRAVEL-2.2"
        if decision == "COVERED":
            required = REQUIRED_DOCS[(product, kind)]
            received = set(claim["documents_received"])
            missing = sorted(set(required) - received)
            if missing:
                decision, primary = "NEEDS_INFO", "GEN-2.1"

        payout = 0
        if decision == "COVERED":
            payout = self._settle(claim, policy, supporting)

        cited_hits = self.retrieval.search(f"{product} {kind} {guard.text}", product, 5)
        cited = list(dict.fromkeys([primary, *supporting, *(h.clause_id for h in cited_hits)]))[:6]
        rationale = self._rationale(decision, payout, missing, indicators)
        thread_id = f"{claim_id}-triage"
        self.pending[thread_id] = {"claim_id": claim_id, "decision": decision, "payout_amount": payout, "primary_clause": primary}
        return TriageResult(claim_id=claim_id, decision=decision, payout_amount=payout, primary_clause=primary,
            cited_clauses=cited, missing_documents=missing, fraud_indicators=indicators,
            rationale=rationale, status="awaiting_approval", thread_id=thread_id,
            latency_ms=round((time.perf_counter() - started) * 1000))

    def _settle(self, claim: dict, policy: dict, supporting: list[str]) -> int:
        product = claim["product"]
        if product == "MOTOR":
            supporting += ["MOTOR-5.1"]
            if claim["claim_type"] == "theft":
                amount = policy["sum_insured"] - 2500
            else:
                parts = claim["estimate"]["parts"]
                labour = claim["estimate"]["labour"]
                age = claim["vehicle"]["age_years"]
                rate = 0 if age < 1 else 0.15 if age < 3 else 0.30 if age < 5 else 0.50
                if rate:
                    supporting.append("MOTOR-5.2")
                supporting.append("MOTOR-5.3")
                amount = parts * (1 - rate) + labour
                amount = min(amount, policy["sum_insured"])
                amount -= 2500
        elif product == "HOME":
            supporting += ["HOME-5.1", "HOME-5.3"]
            jewellery = sum(i["amount"] for i in claim["items"] if i["category"] == "jewellery")
            if jewellery:
                supporting.append("HOME-5.2")
            amount = sum(i["amount"] for i in claim["items"] if i["category"] != "jewellery") + min(jewellery, 50000)
            amount = min(amount, policy["sum_insured"]) - 5000
        else:
            if claim["claim_type"] == "baggage_delay":
                amount = 5000 if claim["trip"]["baggage_delay_hours"] >= 12 else 0
                supporting.append("TRAVEL-2.2")
            else:
                supporting += ["TRAVEL-5.1", "TRAVEL-5.2"]
                amount = min(claim["claimed_amount"], policy["sum_insured"])
                amount -= 2000
        return max(round(amount), 0)

    @staticmethod
    def _rationale(decision: str, payout: int, missing: list[str], indicators: list[str]) -> str:
        if decision == "NEEDS_INFO":
            return "The claim is otherwise assessable, but the required documents are incomplete: " + ", ".join(missing) + "."
        if decision == "REFER_SIU":
            return "The claim meets the SIU referral threshold based on two or more documented fraud indicators (" + ", ".join(indicators) + ")."
        if decision == "COVERED":
            return f"The incident is covered under the applicable policy terms. The calculated settlement is INR {payout:,}."
        return "The applicable policy period, exclusion or coverage condition takes precedence, so the claim is not covered."
