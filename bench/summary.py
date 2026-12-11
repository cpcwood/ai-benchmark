from __future__ import annotations

from statistics import mean, median

LEGEND = (
    "Medians over successful runs, with the range in brackets. Model s is time spent "
    "waiting on the API and Tool s is time blocked on tools. Startup ms runs from "
    "process start to the first API request. Turn first token ms "
    "is the median over every turn in the group. Stream tokens/s is measured after "
    "the first token; elsewhere it is output tokens over Model s. USD is the list "
    "price the CLI reports. Longest gap ms is the longest wait between streamed "
    "chunks outside thinking. Retries and Cut turns are totals over all runs: API "
    "retries the CLI reported and turns that ended with no stop reason."
)


def render(title: str, environment: dict, records: list[dict]) -> str:
    rows = [[key, _flatten(value)] for key, value in environment.items()]
    sections = [f"# {title}", _table(["Field", "Value"], rows)]
    for benchmark, heading, columns, key, row in LAYOUTS:
        groups = _groups([r for r in records if r["benchmark"] == benchmark], key)
        if groups:
            # Sorting on the leading task name alone keeps the order models and efforts ran in.
            ordered = sorted(groups.items(), key=lambda item: item[0][:-2])
            body = [[*name, *row(runs)] for name, runs in ordered]
            sections += [f"## {heading}", _table(columns, body)]
    sections.append(LEGEND)
    return "\n\n".join(sections) + "\n"


def wall_s(record: dict) -> float:
    return record["cli"]["duration_ms"] / 1000


def model_s(record: dict) -> float:
    return record["cli"]["duration_api_ms"] / 1000


def tool_s(record: dict) -> float:
    return sum(_tool_wait_ms(turn) for turn in record["turns"]) / 1000


def _tool_wait_ms(turn: dict) -> int:
    results = [block["result_ms"] for block in turn["blocks"] if "result_ms" in block]
    return max(0, max(results) - turn["end_ms"]) if results else 0


def startup_ms(record: dict) -> int:
    return record["turns"][0]["request_ms"]


def output_tokens(record: dict) -> int:
    return record["cli"]["usage"]["output_tokens"]


def stream_rate(record: dict) -> float:
    cli = record["cli"]
    return output_tokens(record) / ((cli["duration_ms"] - cli["ttft_stream_ms"]) / 1000)


def model_rate(record: dict) -> float:
    return output_tokens(record) / model_s(record)


def thinking_share(record: dict) -> float:
    details = record["cli"]["usage"].get("output_tokens_details") or {}
    return 100 * (details.get("thinking_tokens") or 0) / output_tokens(record)


def turn_first_token_ms(records: list[dict]) -> str:
    waits = [
        t["cli_ttft_ms"] for r in records for t in r["turns"] if t.get("cli_ttft_ms")
    ]
    return f"{median(waits):.0f}" if waits else "n/a"


def longest_gap_ms(record: dict) -> int | None:
    blocks = [block for turn in record["turns"] for block in turn["blocks"]]
    gaps = [
        b["max_gap_ms"]
        for b in blocks
        if b.get("type") != "thinking" and "max_gap_ms" in b
    ]
    return max(gaps) if gaps else None


def retries(record: dict) -> int | None:
    return len(record["retries"]) if "retries" in record else None


def cut_turns(record: dict) -> int:
    return sum(1 for turn in record["turns"] if not turn.get("stop_reason"))


def _serving_cells(runs: list[dict]) -> list[str]:
    good = _successful(runs)
    return [
        _mid(good, longest_gap_ms, 0),
        _total(runs, retries),
        _total(runs, cut_turns),
    ]


def _stream_row(runs: list[dict]) -> list[str]:
    good = _successful(runs)
    return [
        f"{len(good)}/{len(runs)}",
        _mid(good, startup_ms, 0),
        _mid(good, lambda r: r["cli"]["ttft_stream_ms"], 0),
        _mid(good, stream_rate),
        _mid(good, thinking_share, 0),
        _spread(good, wall_s),
        *_serving_cells(runs),
    ]


def _task_row(runs: list[dict]) -> list[str]:
    passed = sum(r.get("passed") or 0 for r in runs)
    return [f"{passed}/{len(runs)}", *_agent_cells(runs)]


def _project_row(runs: list[dict]) -> list[str]:
    scores = [r["passed"] / r["total"] if r.get("total") else 0 for r in runs]
    return [f"{100 * mean(scores):.1f}%", *_agent_cells(runs)]


def _agent_cells(runs: list[dict]) -> list[str]:
    good = _successful(runs)
    return [
        f"{len(good)}/{len(runs)}",
        _spread(good, wall_s),
        _mid(good, model_s),
        _mid(good, tool_s),
        _mid(good, lambda r: r["cli"]["num_turns"], 0),
        turn_first_token_ms(good),
        _mid(good, model_rate),
        _mid(good, output_tokens, 0),
        _mid(good, thinking_share, 0),
        f"{mean(r['cli'].get('total_cost_usd') or 0 for r in runs):.2f}",
        *_serving_cells(runs),
    ]


SERVING_COLUMNS = ["Longest gap ms", "Retries", "Cut turns"]
AGENT_COLUMNS = [
    "Runs",
    "Wall s",
    "Model s",
    "Tool s",
    "Turns",
    "Turn first token ms",
    "Tokens/s",
    "Output tokens",
    "Thinking %",
    "USD per run",
    *SERVING_COLUMNS,
]
STREAM_COLUMNS = [
    "Runs",
    "Startup ms",
    "First token ms",
    "Tokens/s",
    "Thinking %",
    "Total s",
    *SERVING_COLUMNS,
]
SESSION = ["Model", "Effort"]
LAYOUTS = [
    (
        "stream",
        "Stream: one long answer, tools off",
        [*SESSION, *STREAM_COLUMNS],
        lambda r: (r["model"], r["effort"]),
        _stream_row,
    ),
    (
        "tasks",
        "Tasks: short exercises, one session each",
        [*SESSION, "Passed", *AGENT_COLUMNS],
        lambda r: (r["model"], r["effort"]),
        _task_row,
    ),
    (
        "projects",
        "Projects: built against official test suites",
        ["Project", *SESSION, "Cases passed", *AGENT_COLUMNS],
        lambda r: (r["task"], r["model"], r["effort"]),
        _project_row,
    ),
]


def _groups(records: list[dict], key) -> dict:
    groups = {}
    for record in records:
        groups.setdefault(key(record), []).append(record)
    return groups


def _successful(records: list[dict]) -> list[dict]:
    return [record for record in records if not record.get("error")]


def _mid(records: list[dict], value, digits: int = 1) -> str:
    values = _known(records, value)
    return f"{median(values):.{digits}f}" if values else "n/a"


def _total(records: list[dict], value) -> str:
    values = _known(records, value)
    return str(sum(values)) if values else "n/a"


def _known(records: list[dict], value) -> list:
    return [found for found in map(value, records) if found is not None]


def _spread(records: list[dict], value) -> str:
    if not records:
        return "n/a"
    values = [value(record) for record in records]
    return f"{median(values):.1f} ({min(values):.1f}-{max(values):.1f})"


def _flatten(value: object) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{key}: {item}" for key, item in value.items())
    return "unknown" if value is None else str(value)


def _table(columns: list[str], rows: list[list]) -> str:
    lines = [_line(columns), _line(["---"] * len(columns))]
    lines += [_line(row) for row in rows]
    return "\n".join(lines)


def _line(cells: list) -> str:
    return "| " + " | ".join(str(cell) for cell in cells) + " |"
