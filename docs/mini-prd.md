# Mini PRD — LeadPilot AI

## Problem, users and scope
A small technology services business receives Instagram and website enquiries. Manual copying and triage delay follow-up and risk losing high-intent prospects. Primary users are sales operators and a sales manager; prospective customers are indirect users. The MVP normalizes enquiries, extracts qualification facts, creates a deduplicated CRM record, scores it, and prepares a next action. It is intentionally a local synthetic-data prototype.

## User experience
An operator replays a lead through either source and sees the record, qualification signals, confidence, status, owner and audit. A qualified Hot prospect receives a consultation invitation, can reply with a preferred window, and has the preference logged. A Warm prospect gets up to two clarifying questions or a service-specific follow-up. A Cold prospect is parked without unnecessary messaging. The sales reviewer owns sensitive, ambiguous, conflicting identity and failure cases; the audit trail explains the handover. Opt-out stops automation immediately.

## Success metrics (proposed, not measured production outcomes)

| Metric | Definition | Pilot target |
|---|---|---|
| Speed to lead | Median webhook to first valid action | Under 15 seconds |
| Hot recall | True Hot correctly scored / labelled Hot | ≥90% on held-out set |
| Routing correctness | Correct actions / evaluated events | ≥95% |
| Duplicate protection | Replays with no duplicate lead or message | 100% in regression tests |
| Handover acceptance | Assigned cases accepted within business SLA / handovers | ≥90% within 4 business hours |
| Opt-out compliance | Automated sends after opt-out | Zero |

## Boundaries and risks
No real messaging, calendar access, fuzzy identity, or automatic sales commitment in MVP. False Hot results waste time; false Cold results lose revenue; ambiguous cases therefore enter review. Regex safety checks can miss paraphrased or multilingual abuse; model evidence may be hallucinated; handover protects uncertain cases but increases workload. Contact data needs access controls, retention limits and stronger redaction. Costs depend on live token use, not offline latency. Real deployment requires provider authentication, delivery status callbacks, scheduling, and a consent-aware outbox.

## Rollout and acceptance
First demonstrate synthetic flows and reliability tests. Next run both real prompt variants, review misclassifications with sales, and evaluate held-out examples. Then add an authenticated CRM, verified booking/calendar and messaging integrations in a sandbox. Launch a limited human-approved pilot, monitor Hot recall and opt-out compliance, and use accepted/rejected handovers and outcomes to tune scoring. Stop rollout if any unauthorized messages are observed.
