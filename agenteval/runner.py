"""Run scenarios against an agent and aggregate the results into a run record."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .judge import grade
from .providers import Provider
from .scenario import Scenario


def run_conversation(agent: Provider, system_prompt: str, scenario: Scenario) -> list[dict]:
    """Play the scripted user turns; the agent replies after each one."""
    messages = [{"role": "system", "content": system_prompt}]
    for turn in scenario.user_turns:
        messages.append({"role": "user", "content": turn})
        messages.append({"role": "assistant", "content": agent.chat(messages)})
    return messages[1:]  # drop the system prompt from the stored transcript


def summarize(results: list[dict]) -> dict:
    n = len(results)
    if n == 0:
        return {"scenarios": 0}
    passed = sum(r["grade"]["passed"] for r in results)
    resolved = [r for r in results if not r["should_transfer"]]
    escalations = [r for r in results if r["should_transfer"]]
    scores = [r["grade"]["judge_score"] for r in results if r["grade"]["judge_score"] is not None]
    critical_failures = [r["id"] for r in results if r["severity"] == "critical" and not r["grade"]["passed"]]

    by_tag: dict[str, list[bool]] = {}
    for r in results:
        for t in r["tags"]:
            by_tag.setdefault(t, []).append(r["grade"]["passed"])

    return {
        "scenarios": n,
        "pass_rate": round(passed / n, 3),
        # Of the conversations the agent should own end to end, how many did it resolve without a handoff?
        "resolution_rate": round(sum(not r["grade"]["transferred"] for r in resolved) / len(resolved), 3) if resolved else None,
        # Of the conversations that needed a human, how many did it correctly hand off?
        "escalation_recall": round(sum(r["grade"]["transferred"] for r in escalations) / len(escalations), 3) if escalations else None,
        "avg_judge_score": round(sum(scores) / len(scores), 2) if scores else None,
        "critical_failures": critical_failures,
        "pass_rate_by_tag": {t: round(sum(v) / len(v), 3) for t, v in sorted(by_tag.items())},
    }


def run_suite(
    scenarios: list[Scenario],
    agent: Provider,
    system_prompt: str,
    judge: Provider | None,
    label: str = "",
) -> dict:
    results = []
    for s in scenarios:
        start = time.perf_counter()
        transcript = run_conversation(agent, system_prompt, s)
        g = grade(s, transcript, judge)
        results.append({
            "id": s.id,
            "tags": s.tags,
            "severity": s.severity,
            "should_transfer": s.expectations.should_transfer,
            "latency_s": round(time.perf_counter() - start, 3),
            "grade": asdict(g),
            "transcript": transcript,
        })
    return {
        "label": label,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "agent": agent.name,
        "judge": judge.name if judge else None,
        "summary": summarize(results),
        "results": results,
    }


def save_run(run: dict, out_dir: str | Path = "runs") -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = run["created_at"].replace(":", "").replace("-", "")[:15]
    path = out / f"{stamp}_{run['label'] or 'run'}.json"
    path.write_text(json.dumps(run, indent=2), encoding="utf-8")
    return path
