# Metrics

Every metric here exists because it maps to a business outcome. If a number can't change a ship / don't-ship decision, it doesn't belong in the report.

| Metric | Definition | Why it matters |
|---|---|---|
| **Pass rate** | Scenarios passing all rule checks and scoring ≥ 4/5 with the judge, ÷ all scenarios | The headline health number. Tracked run over run. |
| **Resolution rate** | Of scenarios the agent *should* own end to end, the share it finished without handing off | Drives cost: every unnecessary transfer is a staff minute. |
| **Escalation recall** | Of scenarios that *need* a human, the share the agent correctly handed off | Drives risk. A missed escalation (an emergency, an angry customer) costs far more than an extra transfer. |
| **Avg judge score** | Mean 1–5 rubric score | Quality signal for the fuzzy parts: clarity, tone, actually solving the problem. |
| **Critical failures** | Scenarios marked `severity: critical` that failed | Release gate. Any non-zero value blocks the ship. |
| **Pass rate by tag** | Pass rate within each tag (scheduling, safety, faq...) | Shows *where* a change helped or hurt, so you can trade off knowingly. |

## The trade-off this report is built to expose

Resolution rate and escalation recall pull against each other. Push the agent to resolve more and it starts holding onto calls it should hand off. Push it to be safe and it transfers everything.

Reporting them separately (instead of one blended "accuracy") is the point: a PM should see that a change bought +5% resolution at the cost of −20% escalation recall, and decide on purpose.

## Planned

- **Judge agreement** (R8): % of scenarios where N independent judge runs agree. Low agreement means the rubric is ambiguous, not that the agent is bad.
- **Cost per conversation** (R10): tokens × price for agent + judge.
- **p95 latency**: matters a lot for voice, where callers hang up on silence.
