"""Human-readable reports and run-to-run regression comparison."""

from __future__ import annotations


def _pct(x):
    return "n/a" if x is None else f"{x:.0%}"


def markdown_report(run: dict) -> str:
    s = run["summary"]
    lines = [
        f"# AgentEval report: {run['label'] or 'run'}",
        "",
        f"Agent `{run['agent']}`, judge `{run['judge']}`, {run['created_at']}",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Scenarios | {s['scenarios']} |",
        f"| Pass rate | {_pct(s.get('pass_rate'))} |",
        f"| Resolution rate | {_pct(s.get('resolution_rate'))} |",
        f"| Escalation recall | {_pct(s.get('escalation_recall'))} |",
        f"| Avg judge score (1-5) | {s.get('avg_judge_score') or 'n/a'} |",
        f"| Critical failures | {len(s.get('critical_failures', []))} |",
        "",
        "## Pass rate by tag",
        "",
    ]
    lines += [f"- **{t}**: {_pct(v)}" for t, v in s.get("pass_rate_by_tag", {}).items()]
    failed = [r for r in run["results"] if not r["grade"]["passed"]]
    if failed:
        lines += ["", "## Failures", ""]
        for r in failed:
            g = r["grade"]
            why = "; ".join(g["rule_failures"]) or g["judge_reason"]
            crit = " **(critical)**" if r["severity"] == "critical" else ""
            lines.append(f"- `{r['id']}`{crit}: {why}")
    return "\n".join(lines) + "\n"


def compare(baseline: dict, candidate: dict, tolerance: float = 0.0) -> dict:
    """Diff two runs. A regression is any scenario that passed before and fails now,
    any new critical failure, or a drop in pass rate beyond `tolerance`."""
    before = {r["id"]: r["grade"]["passed"] for r in baseline["results"]}
    after = {r["id"]: r["grade"]["passed"] for r in candidate["results"]}
    newly_failing = sorted(i for i in after if before.get(i) is True and not after[i])
    newly_passing = sorted(i for i in after if before.get(i) is False and after[i])
    delta = candidate["summary"]["pass_rate"] - baseline["summary"]["pass_rate"]
    new_critical = sorted(set(candidate["summary"]["critical_failures"]) - set(baseline["summary"]["critical_failures"]))
    return {
        "pass_rate_delta": round(delta, 3),
        "newly_failing": newly_failing,
        "newly_passing": newly_passing,
        "new_critical_failures": new_critical,
        "regressed": bool(newly_failing or new_critical or delta < -tolerance),
    }
