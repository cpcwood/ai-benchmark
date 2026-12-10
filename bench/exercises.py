from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from bench import claude, sources

REPOSITORY = "https://github.com/Aider-AI/polyglot-benchmark"
COMMIT = "7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f"
PRACTICE = Path("python/exercises/practice")
DEFAULT_EXERCISES = ["bowling", "forth", "poker"]
TEST_COMMAND = ["python3", "-m", "unittest", "discover", "-p", "*_test.py"]
TEST_TIMEOUT_SECONDS = 120
REQUEST = claude.Request(
    prompt=(
        "Read the files in .docs and implement the solution in the existing stub file. "
        "Do not edit the test file. Check your work with "
        "`python3 -m unittest discover -p '*_test.py'` and stop when the tests pass."
    ),
    flags=[
        "--permission-mode",
        "acceptEdits",
        "--allowedTools",
        "Bash(python3 -m unittest *)",
        "--max-budget-usd",
        "5",
    ],
    timeout_seconds=1200,
)


def attempt(cache: Path, exercise: str, session: claude.Session) -> dict:
    checkout = sources.fetch(cache, REPOSITORY, COMMIT)
    # A fresh directory outside any repo keeps parent CLAUDE.md files and git state out of the run.
    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary) / exercise
        shutil.copytree(
            checkout / PRACTICE / exercise,
            workspace,
            # .meta holds the reference solution.
            ignore=shutil.ignore_patterns(".meta"),
        )
        record = claude.run(REQUEST, session, workspace)
        return {"passed": int(_tests_pass(workspace)), "total": 1, **record}


def _tests_pass(workspace: Path) -> bool:
    try:
        completed = subprocess.run(
            TEST_COMMAND,
            check=False,
            cwd=workspace,
            capture_output=True,
            timeout=TEST_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return False
    return completed.returncode == 0
