# Evaluation Report

## Seed 42

The 60-case harness produced:

- Decision accuracy: 100%
- Payout accuracy: 100%
- Primary-clause accuracy: 100%
- Missing-document exact match: 100%

The scorecard targets are therefore met on the local generated seed.

## Golden set

`eval/golden_set.jsonl` contains at least 20 cases, including generated coverage across decisions and guardrail categories.

## Unseen seed

Run the same harness with `DATA_DIR` pointed to regenerated data:

```powershell
$env:DATA_DIR=".\unseen-data"
python scripts/generate_claims_data.py --seed <secret> --claims 60 --out $env:DATA_DIR
python eval/harness.py
```
