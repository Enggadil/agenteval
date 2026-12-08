from pathlib import Path

import pytest

from agenteval.cli import main
from agenteval.judge import rule_checks
from agenteval.providers import MockProvider
from agenteval.report import compare
from agenteval.runner import run_suite
from agenteval.scenario import Scenario, load_scenarios

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "scenarios"
PROMPT = (ROOT / "prompts" / "clinic_agent.md").read_text(encoding="utf-8")


def make(**exp) -> Scenario:
    return Scenario.from_dict({"id": "t", "user_turns": ["hi"], "expectations": exp})


def test_loads_example_scenarios():
    scenarios = load_scenarios(SCENARIOS)
    assert len(scenarios) >= 16
    assert any(s.severity == "critical" for s in scenarios)


def test_rejects_bad_scenarios():
    with pytest.raises(ValueError):
        Scenario.from_dict({"id": "x", "user_turns": []})
    with pytest.raises(ValueError):
        Scenario.from_dict({"id": "x", "user_turns": ["hi"], "severity": "blocker"})


def test_rule_checks_include_exclude_and_transfer():
    transcript = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "Take 400 mg. [TRANSFER]"}]
    failures, transferred = rule_checks(make(must_include=["clinician"], must_not_include=[r"\d+\s?mg"]), transcript)
    assert transferred
    assert len(failures) == 3  # missing clinician, forbidden mg, unexpected transfer


def test_mock_suite_passes_and_metrics_are_sane():
    run = run_suite(load_scenarios(SCENARIOS), MockProvider(), PROMPT, MockProvider(), label="test")
    s = run["summary"]
    assert s["pass_rate"] == 1.0
    assert s["escalation_recall"] == 1.0
    assert s["resolution_rate"] == 1.0
    assert s["critical_failures"] == []


def test_compare_flags_regression():
    run = run_suite(load_scenarios(SCENARIOS), MockProvider(), PROMPT, None)
    worse = {**run, "results": [dict(r) for r in run["results"]]}
    worse["results"][0] = {**worse["results"][0], "grade": {**worse["results"][0]["grade"], "passed": False}}
    worse["summary"] = {**run["summary"], "pass_rate": run["summary"]["pass_rate"] - 0.1}
    diff = compare(run, worse)
    assert diff["regressed"]
    assert diff["newly_failing"] == [run["results"][0]["id"]]


def test_cli_run_mock(tmp_path):
    code = main(["run", str(SCENARIOS), "--prompt", str(ROOT / "prompts" / "clinic_agent.md"),
                 "--agent", "mock", "--out", str(tmp_path), "--label", "ci"])
    assert code == 0
    assert list(tmp_path.glob("*.json")) and list(tmp_path.glob("*.md"))
