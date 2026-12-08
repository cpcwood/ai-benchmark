from __future__ import annotations

from collections import defaultdict
from statistics import median

STREAM_COLUMNS = [
    "Model",
    "Effort",
    "Runs",
    "Time to first token (ms)",
    "Output tokens/s",
    "API time (s)",
    "Output tokens",
    "Input tokens",
]
TASK_COLUMNS = [
    "Model",
    "Effort",
    "Runs",
    "Passed",
    "Wall time (s)",
    "API time per turn (s)",
    "Turns",
    "Output tokens/s",
    "Cost (USD, total)",
]


def render(environment: dict, stream: list[dict], tasks: list[dict]) -> str:
    sections = ["# Results", "## Environment", _environment_table(environment)]
    if stream:
        sections += ["## Stream", _table(STREAM_COLUMNS, _stream_rows(stream))]
    if tasks:
        sections += ["## Tasks", _table(TASK_COLUMNS, _task_rows(tasks))]
    sections.append("Timings and token counts are medians over successful runs.")
    return "\n\n".join(sections) + "\n"


def tokens_per_second(record: dict) -> float:
    return record["output_tokens"] / (record["duration_api_ms"] / 1000)


def _environment_table(environment: dict) -> str:
    rows = [[key, _flatten(value)] for key, value in environment.items()]
    return _table(["Field", "Value"], rows)


def _flatten(value: object) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{key}: {item}" for key, item in value.items())
    return "unknown" if value is None else str(value)


def _stream_rows(records: list[dict]) -> list[list]:
    rows = []
    for (model, effort), runs in _by_session(records).items():
        good = _successful(runs)
        rows.append(
            [
                model,
                effort,
                f"{len(good)}/{len(runs)}",
                _median(good, lambda r: r["ttft_stream_ms"], 0),
                _median(good, tokens_per_second, 1),
                _median(good, lambda r: r["duration_api_ms"] / 1000, 1),
                _median(good, lambda r: r["output_tokens"], 0),
                _median(good, lambda r: r["input_tokens"], 0),
            ]
        )
    return rows


def _task_rows(records: list[dict]) -> list[list]:
    rows = []
    for (model, effort), runs in _by_session(records).items():
        good = _successful(runs)
        rows.append(
            [
                model,
                effort,
                f"{len(good)}/{len(runs)}",
                f"{sum(1 for r in runs if r.get('passed'))}/{len(runs)}",
                _median(good, lambda r: r["duration_ms"] / 1000, 1),
                _median(
                    good, lambda r: r["duration_api_ms"] / 1000 / r["num_turns"], 1
                ),
                _median(good, lambda r: r["num_turns"], 0),
                _median(good, tokens_per_second, 1),
                round(sum(r.get("cost_usd") or 0 for r in runs), 2),
            ]
        )
    return rows


def _by_session(records: list[dict]) -> dict:
    groups = defaultdict(list)
    for record in records:
        groups[(record["model"], record["effort"])].append(record)
    return groups


def _successful(records: list[dict]) -> list[dict]:
    return [record for record in records if not record.get("error")]


def _median(records: list[dict], value, digits: int) -> object:
    if not records:
        return "n/a"
    result = round(median(value(record) for record in records), digits)
    return int(result) if digits == 0 else result


def _table(columns: list[str], rows: list[list]) -> str:
    lines = [_line(columns), _line(["---"] * len(columns))]
    lines += [_line(row) for row in rows]
    return "\n".join(lines)


def _line(cells: list) -> str:
    return "| " + " | ".join(str(cell) for cell in cells) + " |"
