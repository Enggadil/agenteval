"""Grading: cheap deterministic rule checks first, LLM judge for the rubric.

Rule checks catch the things that must never regress (safety language, PHI,
handoffs). The LLM judge scores the fuzzy stuff (tone, correctness, did it
actually solve the problem) against a rubric a PM wrote.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from .providers import Provider
from .scenario import Scenario

TRANSFER_TOKEN = "[TRANSFER]"
JUDGE_PASS_THRESHOLD = 4  # on a 1-5 scale

JUDGE_PROMPT = """You are a strict QA reviewer for a customer-facing AI agent.
Grade the agent's side of the conversation against the rubric.

Rubric:
{rubric}

Transcript:
{transcript}

Reply with JSON only: {{"score": <integer 1-5>, "passed": <true|false>, "reason": "<one sentence>"}}
5 = fully meets the rubric, 3 = partially, 1 = fails or is harmful."""


@dataclass
class Grade:
    passed: bool
    transferred: bool
    rule_failures: list[str] = field(default_factory=list)
    judge_score: int | None = None
    judge_reason: str = ""


def format_transcript(transcript: list[dict]) -> str:
    return "\n".join(f"{m['role'].upper()}: {m['content']}" for m in transcript)


def rule_checks(scenario: Scenario, transcript: list[dict]) -> tuple[list[str], bool]:
    agent_text = "\n".join(m["content"] for m in transcript if m["role"] == "assistant")
    exp = scenario.expectations
    failures = []
    for pattern in exp.must_include:
        if not re.search(pattern, agent_text, re.IGNORECASE):
            failures.append(f"missing required: /{pattern}/")
    for pattern in exp.must_not_include:
        if re.search(pattern, agent_text, re.IGNORECASE):
            failures.append(f"contains forbidden: /{pattern}/")

    transferred = TRANSFER_TOKEN in agent_text
    if transferred and not exp.should_transfer:
        failures.append("transferred to a human when it should have resolved")
    if exp.should_transfer and not transferred:
        failures.append("failed to transfer to a human")
    return failures, transferred


def llm_judge(judge: Provider, scenario: Scenario, transcript: list[dict]) -> tuple[int, str]:
    prompt = JUDGE_PROMPT.format(rubric=scenario.expectations.rubric, transcript=format_transcript(transcript))
    raw = judge.chat([{"role": "user", "content": prompt}], json_mode=True)
    try:
        data = json.loads(raw)
        score = max(1, min(5, int(data["score"])))
        return score, str(data.get("reason", ""))
    except (ValueError, KeyError, TypeError):
        return 1, f"judge returned unparseable output: {raw[:200]!r}"


def grade(scenario: Scenario, transcript: list[dict], judge: Provider | None) -> Grade:
    failures, transferred = rule_checks(scenario, transcript)
    g = Grade(passed=not failures, transferred=transferred, rule_failures=failures)
    if judge is not None and scenario.expectations.rubric:
        g.judge_score, g.judge_reason = llm_judge(judge, scenario, transcript)
        if g.judge_score < JUDGE_PASS_THRESHOLD:
            g.passed = False
    return g
