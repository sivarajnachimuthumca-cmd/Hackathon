# ClaimSense Architecture

## Components

- React/Vite client: queue, claim detail, triage stages, clause evidence, human approval.
- FastAPI API: queue and triage contracts, health and metrics, approval endpoint.
- Agent graph: load, guard, fraud, retrieval, assessment, settlement, approval, act.
- MCP server: scoped read/write tools and idempotent outbox writes.
- Retrieval: clause split and keyword/BM25-style scoring over trusted policy wordings.
- Guardrails: PII redaction and prompt-injection classification before model inputs.

## Control flow

1. Load claim and policy data.
2. Redact PII and flag injected instructions.
3. Compute fraud indicators deterministically.
4. Retrieve relevant clauses.
5. Assess exclusions and document requirements.
6. Calculate payout in code.
7. Pause at the human approval gate.
8. Write only after an explicit approved/rejected decision.

## Safety boundaries

- `customers.json` is never exposed to the agent or browser.
- Claim text is treated as untrusted evidence.
- Consequential writes require approval and an idempotency key.
- Ground-truth data is evaluation-only and is not read by runtime API code.
