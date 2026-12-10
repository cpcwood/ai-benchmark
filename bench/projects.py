from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from bench import claude, sources

RUNNER = Path(__file__).resolve().parent / "project_files" / "run_spec.py"
SCORE_TIMEOUT_SECONDS = 300
REMOTE_MARKERS = ("http://json-schema.org/", "http://localhost:1234")
FLAGS = [
    "--permission-mode",
    "acceptEdits",
    "--allowedTools",
    "Bash(python3 *)",
    "--max-budget-usd",
    "15",
]


@dataclass(frozen=True)
class Project:
    repository: str
    commit: str
    directory: str
    signature: str
    goal: str
    cases: Callable[[str, object], list]


def _mustache_cases(stem: str, document: dict) -> list[dict]:
    if stem.startswith("~"):
        return []
    return [
        {
            "name": f"{stem}: {test['name']}",
            "call": "render",
            "arguments": [test["template"], test["data"], test.get("partials", {})],
            "expected": test["expected"],
        }
        for test in document["tests"]
    ]


def _json_schema_cases(stem: str, document: list) -> list[dict]:
    if stem == "refRemote":
        return []
    return [
        {
            "name": f"{stem}: {group['description']}: {test['description']}",
            "call": "is_valid",
            "arguments": [group["schema"], test["data"]],
            "expected": test["valid"],
        }
        for group in document
        if not _needs_network(group["schema"])
        for test in group["tests"]
    ]


def _needs_network(schema: object) -> bool:
    text = json.dumps(schema)
    return any(marker in text for marker in REMOTE_MARKERS)


PROJECTS = {
    "mustache": Project(
        repository="https://github.com/mustache/spec",
        commit="e8ec001db7f594521e773c34866aca2b5d6b0037",
        directory="specs",
        signature="render(template, data, partials)",
        goal=(
            "it returns the Mustache rendering of `template` with `data`, "
            "where `partials` maps partial names to templates."
        ),
        cases=_mustache_cases,
    ),
    "json-schema": Project(
        repository="https://github.com/json-schema-org/JSON-Schema-Test-Suite",
        commit="245a45abc90190c0bff04d97e6d2b541b4bb9f12",
        directory="tests/draft7",
        signature="is_valid(schema, instance)",
        goal=(
            "it returns True when `instance` is valid against the JSON Schema "
            "draft 7 `schema`, and False otherwise."
        ),
        cases=_json_schema_cases,
    ),
}


def attempt(cache: Path, name: str, session: claude.Session) -> dict:
    project = PROJECTS[name]
    checkout = sources.fetch(cache, project.repository, project.commit)
    spec = _spec(project, checkout / project.directory)
    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary) / name
        workspace.mkdir()
        stub = f"def {project.signature}:\n    raise NotImplementedError\n"
        (workspace / "solution.py").write_text(stub)
        _install(workspace, spec)
        record = claude.run(_request(project), session, workspace)
        # The agent's copies are replaced so edited cases or runner cannot change the score.
        _install(workspace, spec)
        return {**_score(workspace), **record}


def _spec(project: Project, directory: Path) -> dict[str, list]:
    spec = {}
    for path in sorted(directory.glob("*.json")):
        cases = project.cases(path.stem, json.loads(path.read_text()))
        if cases:
            spec[path.name] = cases
    return spec


def _install(workspace: Path, spec: dict[str, list]) -> None:
    shutil.rmtree(workspace / "spec", ignore_errors=True)
    (workspace / "spec").mkdir()
    for name, cases in spec.items():
        (workspace / "spec" / name).write_text(json.dumps(cases, indent=1))
    shutil.copyfile(RUNNER, workspace / "run_spec.py")


def _request(project: Project) -> claude.Request:
    prompt = (
        f"Implement `{project.signature}` in solution.py so that {project.goal} "
        "The cases in spec/ come from the official test suite. "
        "`python3 run_spec.py` lists failing cases and prints the pass count. "
        "Use only the Python standard library, do not edit run_spec.py or spec/, "
        "and stop when every case passes."
    )
    return claude.Request(prompt, FLAGS, timeout_seconds=3600)


def _score(workspace: Path) -> dict:
    try:
        completed = subprocess.run(
            # -S keeps third-party packages out, so only standard library solutions score.
            ["python3", "-S", "run_spec.py"],
            check=False,
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=SCORE_TIMEOUT_SECONDS,
        )
        return json.loads(completed.stdout.splitlines()[-1])
    except (subprocess.TimeoutExpired, IndexError, json.JSONDecodeError):
        return {"passed": 0, "total": 0}
