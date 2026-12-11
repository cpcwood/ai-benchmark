from __future__ import annotations

from statistics import median

DROPPED = object()
DROPPED_KEYS = {
    "session_id",
    "uuid",
    "result",
    "credential_expires_at",
    "written_at",
    "begun_message_ids",
    "permission_denials",
    "iterations",
    # Keyed by subagent names, which can be custom.
    "by_type",
}
# Strings are kept only under these keys, so paths, identifiers and text never reach the results.
STRING_KEYS = {
    "type",
    "subtype",
    "stop_reason",
    "terminal_reason",
    "api_error_status",
    "fast_mode_state",
    "fast_mode_disabled_reason",
    "service_tier",
    "speed",
    "inference_geo",
    "provider",
    "canonicalModel",
    "costBasis",
    "apiKeySource",
    "permissionMode",
}
# These are keyed by the deployment's model name, which a gateway may make identifying.
MODEL_KEYED = {"modelUsage", "model_usage_since_last_result"}
SESSION_FLAGS = [
    "claude_code_version",
    "apiKeySource",
    "permissionMode",
    "served_by_anthropic",
    "sandbox_enabled",
    "fast_mode_state",
    "per_turn_effort_active",
]
SESSION_COUNTS = [
    "tools",
    "mcp_servers",
    "plugins",
    "skills",
    "agents",
    "slash_commands",
]
RETRY_FIELDS = [
    "attempt",
    "max_retries",
    "retry_delay_ms",
    "error_status",
    "no_response",
]
RETRY_ERRORS = {
    "authentication_failed",
    "oauth_org_not_allowed",
    "account_on_hold",
    "billing_error",
    "rate_limit",
    "overloaded",
    "invalid_request",
    "model_not_found",
    "server_error",
    "max_output_tokens",
    "cloud_credential_error",
    "unknown",
}


def parse(events: list[tuple[int, dict]]) -> dict:
    state = {"session": {}, "cli": {}, "turns": [], "open": None, "request_ms": None}
    state.update({"retries": [], "tool_blocks": {}, "chunk_times": {}})
    for at_ms, event in events:
        kind = _kind(event)
        handler = HANDLERS.get(kind)
        if not handler or event.get("parent_tool_use_id"):
            continue
        if kind in NEEDS_OPEN_TURN and state["open"] is None:
            continue
        handler(state, at_ms, event)
    return {key: state[key] for key in ("session", "cli", "turns", "retries")}


def sanitize(value: object, key: str = "") -> object:
    if isinstance(value, dict):
        if key in MODEL_KEYED:
            return [sanitize(item) for item in value.values()]
        kept = {k: sanitize(v, k) for k, v in value.items() if k not in DROPPED_KEYS}
        return {k: v for k, v in kept.items() if v is not DROPPED}
    if isinstance(value, list):
        return [
            item for item in (sanitize(i, key) for i in value) if item is not DROPPED
        ]
    if isinstance(value, str) and key not in STRING_KEYS:
        return DROPPED
    return value


def _kind(event: dict) -> str:
    if event.get("type") == "stream_event":
        return event["event"]["type"]
    if event.get("type") == "system":
        return f"system_{event.get('subtype')}"
    return str(event.get("type"))


def _init(state: dict, at_ms: int, event: dict) -> None:
    session = {key: event.get(key) for key in SESSION_FLAGS}
    session.update({key: len(event.get(key) or []) for key in SESSION_COUNTS})
    state["session"] = {"init_ms": at_ms, **session}


def _status(state: dict, at_ms: int, event: dict) -> None:
    if event.get("status") == "requesting":
        state["request_ms"] = at_ms


def _retry(state: dict, at_ms: int, event: dict) -> None:
    numbers = sanitize({key: event[key] for key in RETRY_FIELDS if key in event})
    error = event.get("error") if event.get("error") in RETRY_ERRORS else "other"
    state["retries"].append({"at_ms": at_ms, **numbers, "error": error})


def _message_start(state: dict, at_ms: int, event: dict) -> None:
    if state["open"] is not None:
        cut = {**state["open"], "end_ms": at_ms, "interrupted": True}
        state["turns"].append(cut)
    state["open"] = {
        "request_ms": state["request_ms"],
        "start_ms": at_ms,
        "cli_ttft_ms": event.get("ttft_ms"),
        "usage": sanitize(event["event"]["message"].get("usage") or {}),
        "blocks": [],
    }


def _block_start(state: dict, at_ms: int, event: dict) -> None:
    content = event["event"]["content_block"]
    block = {"type": content.get("type"), "start_ms": at_ms, "chunks": 0}
    if content.get("type") == "tool_use":
        block["tool"] = _tool_name(content.get("name"))
        state["tool_blocks"][content.get("id")] = block
    state["chunk_times"][id(block)] = [at_ms]
    state["open"]["blocks"].append(block)


def _tool_name(name: object) -> str:
    # MCP tool names embed the server name, which may identify an employer.
    return "mcp" if str(name).startswith("mcp__") else str(name)


def _block_delta(state: dict, at_ms: int, event: dict) -> None:
    block = _block(state, event)
    if block:
        block["chunks"] += 1
        state["chunk_times"][id(block)].append(at_ms)


def _block_stop(state: dict, at_ms: int, event: dict) -> None:
    block = _block(state, event)
    if block:
        block["end_ms"] = at_ms
        times = state["chunk_times"][id(block)]
        gaps = [later - earlier for earlier, later in zip(times, times[1:])]
        if gaps:
            block["max_gap_ms"] = max(gaps)
            block["median_gap_ms"] = round(median(gaps))


def _block(state: dict, event: dict) -> dict | None:
    blocks = state["open"]["blocks"]
    index = event["event"].get("index", -1)
    return blocks[index] if 0 <= index < len(blocks) else None


def _message_delta(state: dict, at_ms: int, event: dict) -> None:
    turn = state["open"]
    turn["stop_reason"] = event["event"]["delta"].get("stop_reason")
    turn["usage"].update(sanitize(event["event"].get("usage") or {}))


def _message_stop(state: dict, at_ms: int, event: dict) -> None:
    state["turns"].append({**state["open"], "end_ms": at_ms})
    state["open"] = None


def _assistant(state: dict, at_ms: int, event: dict) -> None:
    turn = state["open"] or (state["turns"][-1] if state["turns"] else None)
    if turn and event.get("thinking_duration_ms") is not None:
        turn["cli_thinking_ms"] = event["thinking_duration_ms"]


def _tool_results(state: dict, at_ms: int, event: dict) -> None:
    content = (event.get("message") or {}).get("content")
    for item in content if isinstance(content, list) else []:
        block = state["tool_blocks"].get(item.get("tool_use_id"))
        if block:
            block["result_ms"] = at_ms
            block["failed"] = bool(item.get("is_error"))


def _result(state: dict, at_ms: int, event: dict) -> None:
    denials = event.get("permission_denials") or []
    cli = sanitize(event)
    cli["permission_denials"] = [_tool_name(d.get("tool_name")) for d in denials]
    state["cli"] = {"result_ms": at_ms, **cli}


NEEDS_OPEN_TURN = {
    "content_block_start",
    "content_block_delta",
    "content_block_stop",
    "message_delta",
    "message_stop",
}
HANDLERS = {
    "system_init": _init,
    "system_status": _status,
    "system_api_retry": _retry,
    "message_start": _message_start,
    "content_block_start": _block_start,
    "content_block_delta": _block_delta,
    "content_block_stop": _block_stop,
    "message_delta": _message_delta,
    "message_stop": _message_stop,
    "assistant": _assistant,
    "user": _tool_results,
    "result": _result,
}
