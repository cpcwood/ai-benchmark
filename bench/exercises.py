from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from bench import claude

REPOSITORY = "https://github.com/Aider-AI/polyglot-benchmark"
COMMIT = "7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f"
PRACTICE = Path("python/exercises/practice")
DEFAULT_EXERCISES = ["bowling", "forth", "poker", "wordy", "zipper"]
TEST_COMMAND = ["python3", "-m", "unittest", "discover", "-p", "*_test.py"]
TEST_TIMEOUT_SECONDS = 120
SESSION_BUDGET_USD = "5"
PROMPT = (
    "Read the files in .docs and implement the solution in the existing stub file. "
    "Do not edit the test file. Check your work with "
    "`python3 -m unittest discover -p '*_test.py'` and stop when the tests pass."
)
FLAGS = [
    "--permission-mode",
    "acceptEdits",
    "--allowedTools",
    "Bash(python3 -m unittest *)",
    "--max-budget-usd",
    SESSION_BUDGET_USD,
]


def fetch(cache: Path) -> Path:
    checkout = cache / f"polyglot-benchmark-{COMMIT[:12]}"
    if checkout.exists():
        return checkout
    checkout.mkdir(parents=True)
    for arguments in (
        ["init", "-q"],
        ["fetch", "-q", "--depth", "1", REPOSITORY, COMMIT],
        ["checkout", "-q", "FETCH_HEAD"],
    ):
        subprocess.run(["git", *arguments], cwd=checkout, check=True)
    return checkout


def attempt(checkout: Path, exercise: str, session: claude.Session) -> dict:
    # A fresh directory outside any repo keeps parent CLAUDE.md files and git state out of the run.
    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary) / exercise
        shutil.copytree(
            checkout / PRACTICE / exercise,
            workspace,
            # .meta holds the reference solution.
            ignore=shutil.ignore_patterns(".meta"),
        )
        record = claude.run(PROMPT, session, FLAGS, workspace)
        return {"exercise": exercise, "passed": _tests_pass(workspace), **record}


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
