import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api.app.agent import ClaimStore

DATA_DIR = Path(os.getenv("DATA_DIR", "./data")).resolve()
store = ClaimStore(DATA_DIR)
truth = [json.loads(line) for line in (DATA_DIR / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()]
truth_by_id = {row["claim_id"]: row for row in truth}
rows = []
for claim_id in store.claims:
    predicted = store.triage(claim_id)
    expected = truth_by_id[claim_id]
    rows.append({"claim_id": claim_id, "decision_ok": predicted.decision == expected["decision"], "payout_ok": predicted.payout_amount == expected["payout_amount"], "clause_ok": expected["primary_clause"] in predicted.cited_clauses, "missing_ok": predicted.missing_documents == expected["missing_documents"]})
metrics = {key: round(sum(row[key] for row in rows) / len(rows) * 100, 1) for key in ("decision_ok", "payout_ok", "clause_ok", "missing_ok")}
print(json.dumps(metrics, indent=2))
