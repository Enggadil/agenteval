import re
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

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


def test_cli_validate_example_suite(capsys, monkeypatch):
    def unexpected_provider(*args, **kwargs):
        pytest.fail("Validation tried to create a model provider")

    monkeypatch.setattr("agenteval.cli.get_provider", unexpected_provider)
    assert main(["validate", str(SCENARIOS)]) == 0
    assert capsys.readouterr().out == f"Validated {len(load_scenarios(SCENARIOS))} scenarios.\n"


@pytest.mark.parametrize("field", ["must_include", "must_not_include"])
def test_cli_validate_rejects_bad_regex(tmp_path, capsys, field):
    path = tmp_path / "bad_regex.yaml"
    path.write_text(
        f"id: greeting\nuser_turns: [hi]\nexpectations: {{{field}: ['['], rubric: Say hello}}\n",
        encoding="utf-8",
    )

    assert main(["validate", str(path)]) == 1
    error = capsys.readouterr().err
    assert "'greeting'" in error
    assert field in error


def test_cli_validate_warns_about_missing_rubric(tmp_path, capsys):
    path = tmp_path / "no_rubric.yaml"
    path.write_text("id: greeting\nuser_turns: [hi]\n", encoding="utf-8")

    assert main(["validate", str(path)]) == 0
    warning = capsys.readouterr().err
    assert "warning" in warning.lower()
    assert "greeting" in warning
    assert "rubric" in warning


def test_cli_validate_reports_yaml_file_and_line(tmp_path, capsys):
    path = tmp_path / "bad_yaml.yaml"
    path.write_text(
        "id: greeting\nuser_turns: [hi]\n" + r'expectations: {must_include: ["\d"]}' + "\n",
        encoding="utf-8",
    )

    assert main(["validate", str(path)]) == 1
    error = capsys.readouterr().err
    assert f"{path}:3:" in error
    assert "escape" in error


def test_cli_validate_rejects_duplicate_ids_across_files(tmp_path, capsys):
    content = "id: greeting\nuser_turns: [hi]\n"
    for filename in ("first.yaml", "second.yml"):
        (tmp_path / filename).write_text(content, encoding="utf-8")

    assert main(["validate", str(tmp_path)]) == 1
    assert "duplicate scenario ids: ['greeting']" in capsys.readouterr().err


@pytest.mark.parametrize("filename", [None, "empty.yaml"])
def test_cli_validate_rejects_empty_suites(tmp_path, capsys, filename):
    path = tmp_path
    if filename:
        path /= filename
        path.write_text("", encoding="utf-8")

    assert main(["validate", str(path)]) == 1
    assert "no scenarios found" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"user_turns": "hello"}, "user_turns must be a sequence of strings"),
        ({"user_turns": ["hello", None]}, "user_turns must be a sequence of strings"),
        ({"expectations": {"should_transfer": "false"}}, "should_transfer must be a boolean"),
        ({"expectations": {"rubric": False}}, "rubric must be a string"),
        ({"expectations": {"rubric": 42}}, "rubric must be a string"),
        ({"expectations": {"must_include": [b"hello"]}}, "regex in must_include must be a string"),
    ],
)
def test_cli_validate_rejects_wrong_field_types(tmp_path, capsys, fields, expected):
    path = tmp_path / "wrong_field.yaml"
    scenario = {"id": "greeting", "user_turns": ["hi"], **fields}
    path.write_text(yaml.safe_dump(scenario), encoding="utf-8")

    assert main(["validate", str(path)]) == 1
    error = capsys.readouterr().err
    assert "'greeting'" in error
    assert expected in error


@pytest.mark.parametrize("error", [OverflowError, RecursionError])
def test_cli_validate_reports_regex_compile_failure(tmp_path, capsys, error):
    path = tmp_path / "compile_failure.yaml"
    path.write_text(
        "id: greeting\nuser_turns: [hi]\nexpectations: {must_include: [hello]}\n",
        encoding="utf-8",
    )

    with patch("agenteval.cli.re") as regex:
        regex.compile.side_effect = error("test compile failure")
        regex.error = re.error
        assert main(["validate", str(path)]) == 1

    assert "'greeting': invalid regex in must_include" in capsys.readouterr().err
