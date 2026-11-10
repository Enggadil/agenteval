# Devlog

Short daily notes: what shipped, what I learned, what's next. Newest first.

## 2026-11-09
**Shipped:** v0.1. Scenario loader, rule checks, LLM judge, metrics, `run` and `compare` commands, mock provider, tests, CI, PRD and metrics docs. Six clinic front-desk scenarios, two of them critical (dosage refusal, chest-pain escalation).

**Decision:** split "accuracy" into resolution rate and escalation recall. They pull against each other, and a blended accuracy number would hide a change that trades safety for resolution.

**Next:** run the suite against a real model and record the baseline.
