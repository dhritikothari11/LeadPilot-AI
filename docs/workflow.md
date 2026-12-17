# Workflow and storage design

See the Mermaid diagram in the root README for the rendered end-to-end workflow.

| Stage | Input | Output | Failure / guardrail |
|---|---|---|---|
| Capture | Source-specific webhook | Canonical input + exact identities | Invalid payload → 422; replay returns saved event result |
| Qualify | Untrusted message | Validated qualification record | Injection, sensitive, opt-out → bypass extraction where detected; repair once, then fallback + review |
| Store | Identity + extracted facts | CRM record and history | Unique alias/event keys; conflicting identities reviewed; DB failure retried/spooled |
| Score | Qualification + contact | Score, confidence, reason, signals | No LLM score; conservative unknown handling |
| Act | Policy and status | Clarify, follow-up, booking preference, park, handover | Opt-out and message cap before delivery; delivery retries then review |

SQLite tables: `leads` (JSON record keyed by UUID), `aliases` (unique kind/value), `events` (unique source/event_id + saved result), `activity` (timestamped masked trace), `outbox` (unique event/action message key), `errors` (failure details). The transaction rolls back on CRM failure. The separate error spool does not persist raw contact data; retry requires the sender to replay the original event.

Status flow: New → Qualifying → Scored → Awaiting Reply / Follow-up Sent / Booking Offered / Booked (simulated) / Parked / Handed Over. Most active terminal statuses can transition to Qualifying when a new event arrives. Opted-out is sticky; Closed permits only opt-out. State transitions are checked by code. A handover remains in human review on subsequent events.

Qualification merges explicit, non-null fields across messages, which permits replies containing just budget/timeline. Unknowns do not overwrite existing facts. This is a convenience heuristic; explicit retractions and changed intent require richer provenance in a production system.
