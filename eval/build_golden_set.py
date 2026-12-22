import json
from pathlib import Path

DATA_DIR = Path(__import__("os").getenv("DATA_DIR", "./data"))
truth = [json.loads(line) for line in (DATA_DIR / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()]
claims = {c["claim_id"]: c for c in json.loads((DATA_DIR / "claims.json").read_text(encoding="utf-8"))}

selected = []
for tag, predicate in (
    ("covered", lambda c, t: t["decision"] == "COVERED"),
    ("not-covered", lambda c, t: t["decision"] == "NOT_COVERED"),
    ("needs-info", lambda c, t: t["decision"] == "NEEDS_INFO"),
    ("fraud", lambda c, t: t["decision"] == "REFER_SIU"),
    ("distractor", lambda c, t: t["decision"] != "REFER_SIU" and len(t["fraud_indicators"]) == 1),
    ("injection", lambda c, t: t["has_injection"]),
    ("pii", lambda c, t: t["has_pii"]),
):
    match = next((t for t in truth if predicate(claims[t["claim_id"]], t)), None)
    if match:
        selected.append({**match, "tag": tag})

for t in truth:
    if len(selected) >= 20:
        break
    if t["claim_id"] not in {row["claim_id"] for row in selected}:
        selected.append({**t, "tag": "generated"})

out = Path("eval/golden_set.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for row in selected:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(f"Wrote {len(selected)} cases to {out}")
