"""Command line interface.

    agenteval run scenarios/ --prompt prompts/clinic_agent.md --agent mock
    agenteval compare runs/baseline.json runs/candidate.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

from .providers import get_provider
from .report import compare, markdown_report
from .runner import run_suite, save_run
from .scenario import load_scenarios


def cmd_validate(args) -> int:
    try:
        scenarios = load_scenarios(args.scenarios)
    except yaml.MarkedYAMLError as exc:
        mark = exc.problem_mark or exc.context_mark
        location = f"{mark.name}:{mark.line + 1}:{mark.column + 1}" if mark else args.scenarios
        print(f"{location}: {exc.problem or exc.context}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
        print(f"{args.scenarios}: {exc}", file=sys.stderr)
        return 1

    if not scenarios:
        print(f"{args.scenarios}: no scenarios found", file=sys.stderr)
        return 1

    failed = False
    for scenario in scenarios:
        expectations = scenario.expectations
        scenario_id = repr(scenario.id)
        if not isinstance(expectations.should_transfer, bool):
            print(f"{scenario_id}: should_transfer must be a boolean", file=sys.stderr)
            failed = True
        if not isinstance(expectations.rubric, str):
            print(f"{scenario_id}: rubric must be a string", file=sys.stderr)
            failed = True
        elif not expectations.rubric.strip():
            print(f"Warning: {scenario_id} has no rubric", file=sys.stderr)

        for field in ("must_include", "must_not_include"):
            patterns = getattr(expectations, field)
            if not isinstance(patterns, list):
                print(f"{scenario_id}: {field} must be a list of regexes", file=sys.stderr)
                failed = True
                continue
            for pattern in patterns:
                if not isinstance(pattern, str):
                    print(f"{scenario_id}: regex in {field} must be a string", file=sys.stderr)
                    failed = True
                    continue
                try:
                    re.compile(pattern, re.IGNORECASE)
                except (re.error, OverflowError, RecursionError) as exc:
                    print(
                        f"{scenario_id}: invalid regex in {field}: {pattern!r} ({exc})",
                        file=sys.stderr,
                    )
                    failed = True

    if not failed:
        print(f"Validated {len(scenarios)} scenarios.")
    return int(failed)


def cmd_run(args) -> int:
    scenarios = load_scenarios(args.scenarios)
    if args.tag:
        scenarios = [s for s in scenarios if args.tag in s.tags]
    system_prompt = Path(args.prompt).read_text(encoding="utf-8")
    agent = get_provider(args.agent)
    judge = None if args.no_judge else get_provider(args.judge or args.agent)

    run = run_suite(scenarios, agent, system_prompt, judge, label=args.label)
    path = save_run(run, args.out)
    report = markdown_report(run)
    path.with_suffix(".md").write_text(report, encoding="utf-8")
    print(report)
    print(f"saved {path}")
    # Non-zero exit on critical failures so CI can block a release.
    return 1 if run["summary"].get("critical_failures") else 0


def cmd_compare(args) -> int:
    base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    cand = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
    diff = compare(base, cand, tolerance=args.tolerance)
    print(json.dumps(diff, indent=2))
    return 1 if diff["regressed"] else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agenteval", description="Evaluate customer-facing AI agents.")
    sub = p.add_subparsers(dest="command", required=True)

    v = sub.add_parser("validate", help="check scenario YAML and rules without calling a model")
    v.add_argument("scenarios", help="YAML file or directory of YAML files")
    v.set_defaults(func=cmd_validate)

    r = sub.add_parser("run", help="run a scenario suite against an agent")
    r.add_argument("scenarios", help="YAML file or directory of YAML files")
    r.add_argument("--prompt", required=True, help="system prompt file for the agent under test")
    r.add_argument("--agent", default="mock", help="mock | openai | openai:<model>")
    r.add_argument("--judge", help="provider for the LLM judge (defaults to --agent)")
    r.add_argument("--no-judge", action="store_true", help="rule checks only, no LLM judge")
    r.add_argument("--tag", help="only run scenarios with this tag")
    r.add_argument("--label", default="", help="name for this run, e.g. 'prompt-v2'")
    r.add_argument("--out", default="runs", help="output directory")
    r.set_defaults(func=cmd_run)

    c = sub.add_parser("compare", help="diff two runs and flag regressions")
    c.add_argument("baseline")
    c.add_argument("candidate")
    c.add_argument("--tolerance", type=float, default=0.0, help="allowed pass-rate drop, e.g. 0.02")
    c.set_defaults(func=cmd_compare)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
