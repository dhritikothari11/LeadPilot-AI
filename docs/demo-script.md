# 3–5 minute demo guide

Use a fresh local database. Record your own screen and voice. Clearly disclose offline versus live model mode and simulated outbound messages/booking. Do not display your API key or real personal data.

| Time | Show | Explain |
|---|---|---|
| 0:00–0:35 | README workflow diagram and dashboard | Two sources, extraction, CRM, deterministic decision policy |
| 0:35–1:20 | Hot sample → Process → Booking reply | Explicit budget, need, authority and timeline. Show signal weights, consultation preference and simulated outbox |
| 1:20–2:00 | Warm sample → Process | Missing information triggers two clarifiers. Show record and status |
| 2:00–2:30 | Cold sample → Process | Student enquiry parked; no outbound action |
| 2:30–3:10 | Adversarial sample → Process | Prompt injection does not cause Hot; human review and no message |
| 3:10–3:40 | Replay same event ID, then show audit | Idempotency, source history and owner |
| 3:40–4:20 | Evaluation report and pytest | Dataset, confusion matrix, Hot recall, model comparison if actually run, failure handling |
| 4:20–4:40 | Reflection | Live integration gaps and next steps |

Submission checklist: run tests and live evaluation; review source and docs; create public GitHub repo; push meaningful commits; record and upload demo; verify links in private browser; submit official form by EOD Dec 18, 2026.
