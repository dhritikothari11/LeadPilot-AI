# Evaluation report — offline

36 ordered synthetic events. Category counts: hot: 5, warm: 5, cold: 5, ambiguous: 5, duplicate: 3, adversarial: 5, noisy: 4, conversation: 4.

Offline mode compares two deterministic extraction stub variants, **not real LLM prompts or models**. Live mode compares versioned prompts on the configured model. Results are development-set results, not an independent generalization estimate.

| Variant | Score accuracy | Hot recall | Field accuracy | Routing | Duplicate handling | Mean / p95 ms | USD/event | Fallbacks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 88.9% | 75.0% | 97.9% | 88.9% | 100.0% | 1.74 / 2.17 | 0.000000 | 0 |
| v2 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 1.85 / 3.45 | 0.000000 | 0 |

## v1 confusion matrix (actual labels in rows, predictions in columns)

| Actual / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 9 | 0 | 3 |
| Warm | 0 | 10 | 1 |
| Cold | 0 | 0 | 13 |

| Class | Precision | Recall | Support |
|---|---:|---:|---:|
| Hot | 100.0% | 75.0% | 12 |
| Warm | 100.0% | 90.9% | 11 |
| Cold | 76.5% | 100.0% | 13 |

Unique CRM leads: 29; outbox rows: 15; identity checks all events: 100.0%; tokens in/out: 0/0.

### Failure analysis

- N01: score Hot → Cold; route booking_offer → human_review; field errors: `{"need": {"expected": "website", "actual": null}, "intent": {"expected": "buying", "actual": "unknown"}}`; identity correct: True.
- N02: score Warm → Cold; route clarify → human_review; field errors: `{"intent": {"expected": "buying", "actual": "unknown"}}`; identity correct: True.
- N03: score Hot → Cold; route booking_offer → human_review; field errors: `{"need": {"expected": "website", "actual": null}, "intent": {"expected": "buying", "actual": "unknown"}}`; identity correct: True.
- N04: score Hot → Cold; route booking_offer → human_review; field errors: `{"intent": {"expected": "buying", "actual": "unknown"}}`; identity correct: True.

## v2 confusion matrix (actual labels in rows, predictions in columns)

| Actual / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 12 | 0 | 0 |
| Warm | 0 | 11 | 0 |
| Cold | 0 | 0 | 13 |

| Class | Precision | Recall | Support |
|---|---:|---:|---:|
| Hot | 100.0% | 100.0% | 12 |
| Warm | 100.0% | 100.0% | 11 |
| Cold | 100.0% | 100.0% | 13 |

Unique CRM leads: 29; outbox rows: 19; identity checks all events: 100.0%; tokens in/out: 0/0.

### Failure analysis

No observed fixture mismatches; this does not prove production accuracy.

## Interpretation

V2 expands service aliases and Hinglish buying-intent recognition. This addresses noisy cases where the baseline misses a genuine project. Hot requires fit, explicit budget/timing and contact; uncertain leads are preserved in the CRM for clarification or review rather than silently discarded. Confidence is heuristic completeness, not a calibrated probability. Review the per-case output before choosing a live prompt.

Field accuracy is exact match across eight qualification fields (including nulls); sparse fields inflate it, so inspect errors individually. Score accuracy includes duplicate, opt-out and conversation events; replayed results are cached. Routing accuracy is exact action match. Duplicate accuracy checks expected lead identity plus replay flag on duplicate fixtures. Latency includes SQLite and extraction; p95 is an empirical order statistic. Cost excludes hosting and is zero for local stubs; live cost is token-based only if prices are supplied.

Next: run the real-model comparison, add blinded held-out leads and non-null-only field metrics, then assess calibration and real-world delivery reliability.
