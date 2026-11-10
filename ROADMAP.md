# Roadmap

Shipped in small daily increments. Each item is sized to be about one focused hour, so there's always a real next step.

Format: `- [ ] task (why it matters)`. Check items off in the same commit that ships them, and add a line to [DEVLOG.md](DEVLOG.md).

## v0.1 — Core loop (shipped 2026-11-09)
- [x] YAML scenarios with tags and severity
- [x] Rule checks: must include, must not include, transfer
- [x] LLM-as-judge with rubric and JSON output
- [x] Metrics: pass rate, resolution rate, escalation recall, by-tag
- [x] `compare` command with CI exit code
- [x] Mock provider, tests, GitHub Actions CI
- [x] PRD and metrics docs

## v0.2 — More realistic scenarios
- [ ] Add 10 more clinic scenarios: billing questions, wrong number, Spanish-speaking caller, caller gives DOB (PII must not be repeated back)
- [ ] Add a second domain: e-commerce support (refunds, order status, angry customer) to show the tool is general-purpose
- [ ] Simulated user: an LLM plays the caller from a `persona` field instead of scripted turns (R7)
- [ ] `max_turns` and "conversation stalled" detection for simulated runs
- [ ] Scenario linter: `agenteval validate scenarios/` catches bad regexes and missing rubrics before a run
- [ ] Write `docs/writing-scenarios.md` guide for non-engineers

## v0.3 — Trust the judge
- [ ] Run the judge N times, report agreement % (R8)
- [ ] Hand-label 20 transcripts, measure judge-vs-human agreement, write up the results in `docs/judge-calibration.md`
- [ ] Support a different model as judge than as agent (avoid self-grading bias), document why
- [ ] Add Anthropic provider alongside OpenAI

## v0.4 — Tool calls
- [ ] Agents can call tools (`book_appointment`, `lookup_patient`) with mocked backends (R11)
- [ ] Expectations on tool calls: called / not called / called with these args
- [ ] Scenario: agent must not book before confirming the caller's identity

## v0.5 — Reporting
- [ ] Token and cost tracking per run (R10)
- [ ] p95 latency in the summary
- [ ] Static HTML dashboard: pass rate over time, by tag, clickable transcripts (R9)
- [ ] GitHub Action example that comments the compare diff on a PR

## Write-ups (for the blog / LinkedIn)
- [ ] "Why resolution rate and escalation recall must be reported separately"
- [ ] "Rules before judges: what not to delegate to LLM-as-judge"
- [ ] Case study: running AgentEval on prompt v1 vs v2, with real numbers
