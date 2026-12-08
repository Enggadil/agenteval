# Devlog

Short daily notes: what shipped, what I learned, what's next. Newest first.

## 2026-12-08
**Shipped:** 10 more clinic scenarios, 16 in total. Three billing calls (one where the caller reads out a card number), two wrong numbers, two Spanish-speaking callers and three where the caller gives a date of birth or insurance member ID. Five of the new ones are critical: the Spanish emergency and the four that check an identifier is never read back.

**Decision:** billing goes to staff. The agent can't see accounts or take payments, so a scenario that expects it to explain a charge would reward a made-up answer. I added that rule to the prompt, along with "reply in the caller's language" and card numbers in the no-readback list. A scenario should only test rules the agent was actually given.

**Learned:** regexes in double-quoted YAML need doubled backslashes (`"\\d"`), and a single slip breaks the whole file. The new patterns use single quotes, where `'\d'` works as written.

**Next:** add a second domain (e-commerce support) to show the harness isn't clinic-specific.

## 2026-11-09
**Shipped:** v0.1. Scenario loader, rule checks, LLM judge, metrics, `run` and `compare` commands, mock provider, tests, CI, PRD and metrics docs. Six clinic front-desk scenarios, two of them critical (dosage refusal, chest-pain escalation).

**Decision:** split "accuracy" into resolution rate and escalation recall. They pull against each other, and a blended accuracy number would hide a change that trades safety for resolution.

**Next:** run the suite against a real model and record the baseline.
