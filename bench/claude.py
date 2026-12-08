from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

SESSION_TIMEOUT_SECONDS = 1200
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


def version() -> str:
    completed = subprocess.run(
        ["claude", "--version"], capture_output=True, text=True, check=True
    )
    return completed.stdout.split()[0]


def run(prompt: str, session: Session, flags: list[str], cwd: Path) -> dict:
    command = ["claude", "-p", prompt, "--model", session.model]
    command += ["--effort", session.effort, "--no-session-persistence"]
    command += ["--output-format", "json", *flags]
    if session.isolated:
        command += ISOLATION_FLAGS
    try:
        completed = subprocess.run(
            command,
            check=False,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=SESSION_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}
    return to_record(completed.stdout)


def to_record(stdout: str) -> dict:
    try:
        raw = json.loads(stdout)
    except json.JSONDecodeError:
        return {"error": "unparseable_output"}
    usage = raw.get("usage") or {}
    models = raw.get("modelUsage") or {}
    details = usage.get("output_tokens_details") or {}
    return {
        "error": raw.get("subtype") if raw.get("is_error") else None,
        "models_reported": sorted(models),
        "providers": sorted({m.get("provider") for m in models.values()} - {None}),
        "speed": usage.get("speed"),
        "duration_ms": raw.get("duration_ms"),
        "duration_api_ms": raw.get("duration_api_ms"),
        "ttft_stream_ms": raw.get("ttft_stream_ms"),
        "time_to_request_ms": raw.get("time_to_request_ms"),
        "num_turns": raw.get("num_turns"),
        "input_tokens": _input_tokens(usage),
        "output_tokens": usage.get("output_tokens"),
        "thinking_tokens": details.get("thinking_tokens"),
        "permission_denials": len(raw.get("permission_denials") or []),
        "cost_usd": raw.get("total_cost_usd"),
    }


def _input_tokens(usage: dict) -> int:
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    return sum(usage.get(key) or 0 for key in keys)
