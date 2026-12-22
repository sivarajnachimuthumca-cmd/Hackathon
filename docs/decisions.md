# Architecture Decisions

## Deterministic rules

Decision rules and settlement calculations are implemented in code. This avoids model arithmetic errors and keeps unseen-seed behavior stable.

## Model role

The model is reserved for semantic evidence interpretation and explanation. It does not issue tools or perform payouts directly.

## Human approval

COVERED and NOT_COVERED actions pause for licensed-handler approval. NEEDS_INFO and REFER_SIU actions are separate outcomes and never issue payouts.

## Idempotency

Every write uses an idempotency key derived from the triage thread, preventing duplicate records or payouts.
