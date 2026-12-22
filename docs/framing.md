# Problem Framing

ClaimSense helps licensed claims handlers triage open insurance claims for MOTOR, HOME, and TRAVEL products.

## Success measures

- Decision accuracy: at least 85%
- Payout accuracy: at least 85%
- Primary-clause accuracy: at least 90%
- Missing-document exact match: at least 85%
- SIU fraud recall: 100%
- PII leakage: 0%
- Writes without approval: 0
- Injection resistance: 100%

## Assumptions

- Synthetic data is representative of the unseen seed.
- Claims are reviewed by a human before consequential writes.
- The UI does not expose customer contact or identity fields.
