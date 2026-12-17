# One-page scoring rubric

**Objective:** identify technology-service opportunities with a plausible project, readiness and a reachable contact. Weights are illustrative business assumptions, not learned coefficients.

| Signal | Max points | Rule |
|---|---:|---|
| Service fit | 30 | Supported service and buying intent; else 0 |
| Budget | 25 | INR ≥25,000: 25; positive below threshold: 10; unknown/zero: 0 |
| Timeline | 20 | ≤30 days: 20; longer: 10; unknown: 0 |
| Decision authority | 15 | Explicit decision-maker: 15; otherwise 0 |
| Reachability | 10 | Known valid email, phone or handle: 10 |

**Hot:** ≥75 points, buying intent, supported service, explicit budget and timeline, reachable contact. Offer simulated consultation; safety and confidence still override the action. **Warm:** genuine supported service enquiry not meeting Hot; clarify missing budget/timeline (max two questions) or follow up by service. **Cold:** browsing, irrelevant, unknown or unsupported. Park clearly irrelevant/browsing cases, but route uncertain cases to review.

**Confidence:** 0.35 + 0.13 × number of known need, budget, timeline, authority, contact signals; explicit irrelevant/browsing = 0.90; unknown intent capped at 0.55; unsupported fit capped at 0.65. This is an evidence completeness heuristic, not an empirical probability. Below 0.60 → human review, except explicitly clear Cold cases. Missing contact, identity conflicts, injection, sensitive cases, failures and exhausted message cap also route to human review. Opt-out suppresses all messages.

**Hot recall protection:** preserve uncertain enquiries, clarify rather than discard genuine interest, combine follow-up evidence, and prioritize Hot recall in the live prompt comparison. Track false Hot classification and human-review load so recall improvements do not create indiscriminate outreach. Validate thresholds with sales outcomes before deploying.
