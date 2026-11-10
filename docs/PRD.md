# PRD: AgentEval

**Owner:** Adil Hussain · **Status:** v0.1 shipped, v0.2 in progress · **Last updated:** 2026-11-09

## 1. Problem

Teams shipping customer-facing LLM agents (support, scheduling, intake, sales) change prompts, models and tools every week. Each change can silently break behavior that worked before. Today most teams catch these regressions in one of three ways:

- someone manually tries a handful of conversations ("vibe check")
- customers complain
- an incident happens (a safety miss, a wrong booking, a leaked identifier)

At Ranea.ai, our clinic voice agents resolved about 80% of calls and transferred 20% to staff. Keeping both numbers healthy while changing prompts every week was the core quality problem, and we had no systematic way to check it before shipping.

## 2. Users

| User | Job to be done | What they need |
|---|---|---|
| **AI PM** (primary) | "Tell me if this change is safe to ship." | One pass/fail answer, plus which scenarios changed |
| **Applied AI engineer** | "Iterate on prompts fast without breaking things." | A CLI, fast runs, CI exit codes |
| **Ops / QA lead** | "Encode what good looks like for our customers." | Scenarios in plain language, no code |
| **Customer / compliance** | "Prove the agent behaves safely." | Reports they can read |

## 3. Goals and non-goals

**Goals (v0.x)**
- A non-engineer can write a new scenario in under 5 minutes.
- A full suite of 50 scenarios runs in under 2 minutes.
- Any critical-scenario failure blocks a release (non-zero exit in CI).
- Run-to-run comparison shows exactly which scenarios regressed.

**Non-goals (for now)**
- Production traffic monitoring / observability (there are good tools for that).
- Voice-specific audio evaluation (latency, ASR errors). Text transcripts first.
- A hosted SaaS. This is a library + CLI.

## 4. Requirements

| # | Requirement | Priority | Status |
|---|---|---|---|
| R1 | Scenarios defined in YAML: scripted user turns, tags, severity | P0 | Done |
| R2 | Deterministic rule checks (must include / must not include / should transfer) | P0 | Done |
| R3 | LLM-as-judge grading against a per-scenario rubric | P0 | Done |
| R4 | Business-level metrics: pass rate, resolution rate, escalation recall | P0 | Done |
| R5 | Compare two runs, flag regressions, CI-friendly exit code | P0 | Done |
| R6 | Offline mock provider so tests and demos need no API key | P0 | Done |
| R7 | Simulated user (LLM plays the caller from a persona) | P1 | Planned |
| R8 | Judge reliability: run N judges, report agreement | P1 | Planned |
| R9 | HTML dashboard for runs over time | P1 | Planned |
| R10 | Cost and token tracking per run | P2 | Planned |
| R11 | Tool-call evaluation (did the agent call `book_appointment` with the right args?) | P1 | Planned |

## 5. Key design decisions

- **Rules before judges.** Safety-critical checks are regexes, not LLM opinions. A judge model can be wrong or drift; "contains 911" cannot. The judge handles quality, rules handle guarantees.
- **Severity, not just pass/fail.** Not all failures are equal. A clumsy reply is a quality issue; a dosage recommendation is a release blocker.
- **Escalation recall is a first-class metric.** For support agents, under-escalating is the most expensive failure. It's measured separately from resolution rate so you can't hide one behind the other.
- **Scenarios are data, not code.** The people who know what "good" looks like (ops, clinicians, support leads) are usually not the people writing Python.

## 6. Success metrics for the project

- Adoption: GitHub stars, forks, external scenario contributions.
- Usefulness: at least one team running it in CI.
- Quality: judge-vs-human agreement above 85% on a labeled set (needs R8).

## 7. Risks

| Risk | Mitigation |
|---|---|
| LLM judge is inconsistent | Temperature 0, structured JSON output, multi-judge agreement (R8), rules for anything critical |
| Scripted turns don't reflect real callers | Simulated user personas (R7); seed scenarios from real anonymized transcripts |
| Overfitting prompts to the eval set | Keep a held-out scenario set; rotate in new scenarios from production failures |
