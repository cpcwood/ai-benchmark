from __future__ import annotations

import json
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from bench import timeline

OUTPUT_FLAGS = [
    "--output-format",
    "stream-json",
    "--verbose",
    "--include-partial-messages",
]
SUSPENDED_LIMIT_MS = 1000
ISOLATION_FLAGS = [
    "--setting-sources",
    "project,local",
    "--strict-mcp-config",
    "--disable-slash-commands",
]


@dataclass(frozen=True)
class Session:
    model: str
    effort: str
    isolated: bool


@dataclass(frozen=True)
class Request:
    prompt: str
    flags: list[str]
    timeout_seconds: int


def version() -> str:
    completed = subprocess.run(
        ["claude", "--version"], capture_output=True, text=True, check=True
    )
    return completed.stdout.split()[0]


def run(request: Request, session: Session, cwd: Path) -> dict:
    command = ["claude", "-p", request.prompt, "--model", session.model]
    command += ["--effort", session.effort, "--no-session-persistence"]
    command += [*OUTPUT_FLAGS, *request.flags]
    if session.isolated:
        command += ISOLATION_FLAGS
    clock_started = time.time()
    events, wall_ms, timed_out = _events(command, cwd, request.timeout_seconds)
    # The monotonic clock stops while the machine sleeps and the wall clock does not.
    suspended_ms = max(0, round((time.time() - clock_started) * 1000) - wall_ms)
    parsed = timeline.parse(events)
    return {
        "error": _error(parsed["cli"], timed_out, suspended_ms),
        "harness_wall_ms": wall_ms,
        "suspended_ms": suspended_ms,
        **parsed,
    }


def _events(command: list[str], cwd: Path, timeout_seconds: int) -> tuple:
    started = time.monotonic()
    events = []
    process = subprocess.Popen(
        command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
    )
    timer = threading.Timer(timeout_seconds, process.kill)
    timer.start()
    with process:
        for line in process.stdout:
            event = _decode(line)
            if event:
                events.append((_elapsed_ms(started), event))
    timed_out = not timer.is_alive()
    timer.cancel()
    return events, _elapsed_ms(started), timed_out


def _elapsed_ms(started: float) -> int:
    return round((time.monotonic() - started) * 1000)


def _decode(line: str) -> dict | None:
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        return None
    return event if isinstance(event, dict) else None


def _error(cli: dict, timed_out: bool, suspended_ms: int) -> str | None:
    if suspended_ms > SUSPENDED_LIMIT_MS:
        return "suspended"
    if timed_out:
        return "timeout"
    if not cli:
        return "no_result"
    if cli.get("is_error"):
        return cli.get("terminal_reason") or cli.get("subtype")
    return None
