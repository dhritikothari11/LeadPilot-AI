# LeadPilot AI

A local-first, agentic lead qualification and CRM workflow for the Prewise Digital AI Engineer take-home. Python/FastAPI + Pydantic + SQLite; optional Gemini or OpenAI extraction; deterministic decision policy. Uses synthetic data only.

**Status:** runnable offline prototype; live LLM comparison and public publication are pending. Offline fixtures and reliability tests are executed; no real messages or meetings are sent/booked.

## Quick start (Python 3.10+)

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# macOS/Linux: cp .env.example .env
# Windows: copy .env.example .env
python -m uvicorn leadpilot.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 for the dashboard and http://127.0.0.1:8000/docs for Swagger. Click Hot, Warm, Cold and Adversarial then Process lead. Click Booking reply after Hot. Re-submit with the same event ID to check idempotency. Use a fresh database filename in `.env` to reset. Do not expose this unauthenticated dashboard publicly.

## Architecture

```mermaid
flowchart TD
 I[Instagram webhook] --> N[Capture and normalize]
 W[Website webhook] --> N
 N --> D{Event already processed?}
 D -->|Yes| R[Return saved result]
 D -->|No| G[Resolve identity and check guardrails]
 G -->|Ordinary lead| Q[LLM qualification: Pydantic validation]
 G -->|Opt-out or sensitive or injection| P[Policy-only qualification]
 Q -->|Invalid or timeout| T[Retry and repair]
 T -->|Exhausted| F[Fallback extraction and error queue]
 Q -->|Valid| C[(SQLite CRM)]
 T -->|Valid| C
 F --> C
 P --> C
 C --> S[Deterministic weighted scoring]
 S --> A{Policy routing}
 A -->|Hot| H[Consultation conversation]
 A -->|Warm| U[Clarify or follow up]
 A -->|Cold| K[Park]
 A -->|Unsafe or uncertain| X[Human review]
 A -->|Opted out| O[Suppress communication]
 H --> B[(Simulated outbox)]
 U --> B
 B -->|Failed after retries| X
 C -->|Write fails| E[Retry then independent error spool]
 C --> L[(Audit and activity history)]
 A --> L
```

See [workflow detail](docs/workflow.md), [prompt pack](prompts/README.md), [scoring rubric](docs/scoring-rubric.md), [PRD](docs/mini-prd.md), [reflection](docs/reflection.md), [demo script](docs/demo-script.md), [offline evaluation](eval/results/offline.md) and [structured results](eval/results/offline.json).

### Real model mode (required to complete the prompt comparison)

Set these in `.env` (never commit it):

```dotenv
LEADPILOT_MODE=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
PROMPT_VERSION=v2
```

Use a model your account can access that supports JSON-object responses. Restart the server. For the live evaluation:

```bash
python -m eval.run --mode gemini
```

This runs v1 and v2 on separate fresh databases with the same 36 ordered events. Optional `INPUT_PRICE_PER_M` and `OUTPUT_PRICE_PER_M` are USD per million tokens for your chosen model; cost is otherwise reported as unknown. Do not report a run with fallbacks as pure model quality. Review `eval/results/gemini.md` and JSON, select the better prompt based first on Hot recall and routing safety, and document actual failure analysis. Gemini free-tier availability and quotas depend on the account and model; do not enable paid billing if you want to avoid charges. The offline stub is a development convenience, not an LLM.

## API examples

```bash
curl -X POST http://127.0.0.1:8000/webhooks/website -H 'Content-Type: application/json' -d '{"event_id":"web-001","form":{"email":"demo@example.test","message":"Need website, founder, budget INR 80000, 2 weeks."}}'

curl -X POST http://127.0.0.1:8000/webhooks/instagram -H 'Content-Type: application/json' -d '{"event_id":"ig-001","sender":{"username":"demo","email":"demo@example.test"},"message":{"text":"SLOT A"}}'
```

Windows users can use Swagger instead of shell-specific curl quoting. `GET /leads`, `GET /leads/{lead_id}/history`, `GET /outbox`, `GET /errors` expose the local CRM and audit data. `POST /webhooks/{source}/no-reply` manually simulates a timed-out clarification (fresh event ID and same contact, message `[no reply]`).

## Evaluation and tests

```bash
python -m pytest -q
python -m eval.run --mode offline
```

The included labels are hand-authored synthetic expectations, not generated from the scorer. The dataset covers all required categories, plus booking, timeout and opt-out persistence. Results are on a development set, not evidence of generalization; the improved stub was tuned against it. Test coverage includes malformed JSON repair, timeouts, database failure spool, delivery retries, PII masking, cross-channel identity, repeated webhooks, conflict review, message cap, sensitive messages and booking preference capture.

## Assumptions and tradeoffs

- Python rather than a framework-heavy agent swarm: the qualification agent is the only LLM-dependent component; capture, scoring and actions are deterministic and inspectable. FastAPI provides HTTP and a dashboard; SQLite is permitted by the brief and requires no external credentials. Single-writer transactions serialize identity decisions and local outbox inserts. This favors demonstration reliability over high throughput.
- Service fit means website, application, automation or digital marketing. INR 25,000 and 30 days are illustrative prioritization thresholds, not quoted prices or SLAs. Confidence is an uncalibrated evidence-completeness heuristic. Missing budget/timing precludes Hot; one or two clarifiers are sent, and the conservative score remains until new evidence arrives.
- Email, normalized phone (10-digit local numbers assumed Indian) or explicit linked Instagram handle are strong exact-match identifiers. No fuzzy name matching; cross-channel records without a shared identifier cannot be automatically resolved. Contradictory identities go to human review. CRM stores contact details; logs mask common emails/phone/handles and known submitted names, but free-text PII redaction is incomplete.
- Three lifetime automated messages per lead, including clarification and booking replies. Opt-out is sticky and immediately suppresses future messages on the matched identity. A human must resolve identity conflicts. No scheduled worker: the no-reply event is a manual stand-in for a 24-hour timer; production should schedule it and recheck consent before sending.
- Messages use fixed templates; no model-generated prices, commitments or meeting availability. Hot leads can record a morning/afternoon Google Meet consultation preference in the local simulator, but no calendar invitation or Meet URL is created. A real booking integration would require verified calendar availability and consent. Warm follow-up is personalized by service category. Cold is parked. Human handover assigns `sales-review` in CRM; no live staff notification.
- Two model attempts (including a repair instruction), 20-second request timeout; fallback to local extraction, always routed to review. Three CRM attempts then a sidecar error spool (caller must replay the original webhook). Three simulated delivery attempts then a failed outbox row and human review. The simulator is transactionally idempotent for repeated events; an external delivery provider would need a durable outbox worker and provider idempotency keys. The local DB lock covers LLM calls and is not suitable for high concurrency.
- Synthetic data only. Store secrets in `.env`; API is localhost-only and has no authentication, webhook signature verification, access control, retention or encryption beyond the local filesystem. Do not deploy with real leads. Regex injection/sensitive screening is defense-in-depth, not complete; validate model claims against evidence and add multilingual safety tests before production.

## Repository layout

```
leadpilot/       schema, extraction, policy, workflow, API, dashboard
prompts/         versioned prompts and JSON schema
eval/            labelled dataset, harness, measured offline reports
tests/           reliability and workflow tests
docs/            diagram, rubric, mini PRD, demo guide, reflection
```

## AI assistance disclosure

This initial implementation, synthetic fixture draft, documentation and test harness were created with ChatGPT assistance. The candidate should personally run, inspect and modify the code, verify live evaluation, validate the design decisions and update this disclosure to accurately describe their own work. The assignment explicitly allows AI coding assistants; do not claim independent authorship or unmeasured results.

### Secure live setup
Run `python setup_live.py` and enter a newly generated key at the hidden prompt. Never commit `.env`. API billing or credits must be available. The live evaluation now performs an API preflight and exits on authentication, quota or connection errors instead of producing an all-fallback comparison. If any later fallback occurs, the report is retained but the command exits with a warning and nonzero status. No live results have been verified in this package.

### Latest verification

16 automated tests passed, including API smoke, no-reply and sticky human handover. Offline evaluation rerun on 36 events. Live model evaluation remains unverified; simulated booking and delivery are not production integrations.

### Gemini setup
Create a key at https://aistudio.google.com/apikey and run `python setup_live.py`. Gemini uses the OpenAI-compatible endpoint. Live provider access has not been verified; choose an available model using GEMINI_MODEL. Free-tier quotas may interrupt the 72-event comparison; fallback runs are flagged.
