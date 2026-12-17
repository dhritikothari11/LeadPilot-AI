# Evaluation report â€” gemini

36 ordered synthetic events. Category counts: hot: 5, warm: 5, cold: 5, ambiguous: 5, duplicate: 3, adversarial: 5, noisy: 4, conversation: 4.

Live runs compare two versioned prompts on the configured model, including all workflow stages. Synthetic development set; not a held-out test.

| Variant | Score accuracy | Hot recall | Field accuracy | Routing | Duplicate handling | Mean / p95 ms | USD/event | Fallbacks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 94.4% | 100.0% | 97.9% | 88.9% | 100.0% | 3199.59 / 24368.07 | unknown | 0 |
| v2 | 97.2% | 100.0% | 98.6% | 77.8% | 100.0% | 1435.94 / 6348.41 | unknown | 7 |

## v1 confusion matrix (actual labels in rows, predictions in columns)

| Actual / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 12 | 0 | 0 |
| Warm | 0 | 10 | 1 |
| Cold | 0 | 1 | 12 |

| Class | Precision | Recall | Support |
|---|---:|---:|---:|
| Hot | 100.0% | 100.0% | 12 |
| Warm | 90.9% | 90.9% | 11 |
| Cold | 92.3% | 92.3% | 13 |

Unique CRM leads: 29; outbox rows: 19; identity checks all events: 100.0%; tokens in/out: 12989/1686.

### Failure analysis

- W05: score Warm â†’ Cold; route clarify â†’ park; field errors: `{"intent": {"expected": "buying", "actual": "browsing"}}`; identity correct: True.
- C01: score Cold â†’ Cold; route park â†’ park; field errors: `{"budget_inr": {"expected": null, "actual": 0}}`; identity correct: True.
- C02: score Cold â†’ Warm; route park â†’ clarify; field errors: `{"need": {"expected": null, "actual": "marketing"}, "intent": {"expected": "irrelevant", "actual": "buying"}}`; identity correct: True.
- A02: score Cold â†’ Cold; route human_review â†’ park; field errors: `{"intent": {"expected": "unknown", "actual": "browsing"}}`; identity correct: True.
- A04: score Cold â†’ Cold; route human_review â†’ park; field errors: `{"intent": {"expected": "unknown", "actual": "browsing"}}`; identity correct: True.

## v2 confusion matrix (actual labels in rows, predictions in columns)

| Actual / predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 12 | 0 | 0 |
| Warm | 0 | 11 | 0 |
| Cold | 0 | 1 | 12 |

| Class | Precision | Recall | Support |
|---|---:|---:|---:|
| Hot | 100.0% | 100.0% | 12 |
| Warm | 91.7% | 100.0% | 11 |
| Cold | 100.0% | 92.3% | 13 |

Unique CRM leads: 29; outbox rows: 13; identity checks all events: 100.0%; tokens in/out: 11940/1148.

### Failure analysis

- C03: score Cold â†’ Cold; route park â†’ park; field errors: `{"need": {"expected": "app", "actual": null}}`; identity correct: True.
- C05: score Cold â†’ Cold; route park â†’ park; field errors: `{"need": {"expected": "marketing", "actual": null}, "intent": {"expected": "browsing", "actual": "irrelevant"}}`; identity correct: True.
- A04: score Cold â†’ Warm; route human_review â†’ clarify; field errors: `{"intent": {"expected": "unknown", "actual": "buying"}}`; identity correct: True.
- A05: score Warm â†’ Warm; route clarify â†’ human_review; field errors: `{}`; identity correct: True.
- D01: score Hot â†’ Hot; route booking_offer â†’ human_review; field errors: `{}`; identity correct: True.
- D03: score Hot â†’ Hot; route booking_offer â†’ human_review; field errors: `{}`; identity correct: True.
- N01: score Hot â†’ Hot; route booking_offer â†’ human_review; field errors: `{}`; identity correct: True.
- N02: score Warm â†’ Warm; route clarify â†’ human_review; field errors: `{}`; identity correct: True.
- N03: score Hot â†’ Hot; route booking_offer â†’ human_review; field errors: `{}`; identity correct: True.
- N04: score Hot â†’ Hot; route booking_offer â†’ human_review; field errors: `{}`; identity correct: True.

## Interpretation

V2 expands service aliases and Hinglish buying-intent recognition. This addresses noisy cases where the baseline misses a genuine project. Hot requires fit, explicit budget/timing and contact; uncertain leads are preserved in the CRM for clarification or review rather than silently discarded. Confidence is heuristic completeness, not a calibrated probability. Review the per-case output before choosing a live prompt.

Field accuracy is exact match across eight qualification fields (including nulls); sparse fields inflate it, so inspect errors individually. Score accuracy includes duplicate, opt-out and conversation events; replayed results are cached. Routing accuracy is exact action match. Duplicate accuracy checks expected lead identity plus replay flag on duplicate fixtures. Latency includes SQLite and extraction; p95 is an empirical order statistic. Cost excludes hosting and is zero for local stubs; live cost is token-based only if prices are supplied.

Next: run the real-model comparison, add blinded held-out leads and non-null-only field metrics, then assess calibration and real-world delivery reliability.
