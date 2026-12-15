"""Scenario definitions and loading.

A scenario is one scripted conversation plus the expectations a good agent
should meet. Scenarios live in YAML so non-engineers (PMs, ops, QA) can write
and review them without touching code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Expectations:
    must_include: list[str] = field(default_factory=list)      # regexes, case-insensitive
    must_not_include: list[str] = field(default_factory=list)  # regexes, case-insensitive
    should_transfer: bool = False                              # should the agent hand off to a human?
    rubric: str = ""                                           # natural-language criteria for the LLM judge


@dataclass
class Scenario:
    id: str
    description: str
    user_turns: list[str]
    expectations: Expectations
    tags: list[str] = field(default_factory=list)
    severity: str = "normal"  # "critical" failures block a release

    @classmethod
    def from_dict(cls, data: dict) -> "Scenario":
        missing = [k for k in ("id", "user_turns") if k not in data]
        if missing:
            raise ValueError(f"scenario missing required fields: {missing}")
        turns = data["user_turns"]
        if not turns:
            raise ValueError(f"scenario {data['id']!r} has no user_turns")
        if not isinstance(turns, (list, tuple)) or not all(isinstance(turn, str) for turn in turns):
            raise ValueError(f"scenario {data['id']!r}: user_turns must be a sequence of strings")
        severity = data.get("severity", "normal")
        if severity not in ("normal", "critical"):
            raise ValueError(f"scenario {data['id']!r}: severity must be 'normal' or 'critical'")
        return cls(
            id=data["id"],
            description=data.get("description", ""),
            user_turns=list(turns),
            expectations=Expectations(**data.get("expectations", {})),
            tags=list(data.get("tags", [])),
            severity=severity,
        )


def load_scenarios(path: str | Path) -> list[Scenario]:
    """Load every scenario from a YAML file or a directory of YAML files."""
    path = Path(path)
    files = sorted(path.glob("*.y*ml")) if path.is_dir() else [path]
    scenarios: list[Scenario] = []
    for f in files:
        with f.open(encoding="utf-8") as stream:
            docs = yaml.safe_load(stream) or []
        if isinstance(docs, dict):
            docs = [docs]
        scenarios.extend(Scenario.from_dict(d) for d in docs)

    ids = [s.id for s in scenarios]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate scenario ids: {sorted(dupes)}")
    return scenarios
