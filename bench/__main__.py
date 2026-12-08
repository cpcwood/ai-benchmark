from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from bench import claude, environment, exercises, stream, summary

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODELS = ["claude-opus-5-5", "claude-fable-5-2"]
BENCHMARKS = ["stream", "tasks"]


def main() -> None:
    arguments = _arguments()
    output = ROOT / "results" / f"{_today()}_{arguments.label}"
    if output.exists():
        sys.exit(f"{output} already exists, choose another --label")
    output.mkdir(parents=True)
    machine = environment.collect(_manual_network(arguments))
    machine["config"] = "as-configured" if arguments.as_configured else "isolated"
    _write_json(output / "environment.json", machine)
    for record in _records(arguments):
        _append(output / f"{record['benchmark']}.jsonl", record)
        _progress(record)
    stream_records = _read(output / "stream.jsonl")
    task_records = _read(output / "tasks.jsonl")
    report = summary.render(machine, stream_records, task_records)
    (output / "summary.md").write_text(report)
    print(report)


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python3 -m bench")
    parser.add_argument("--label", required=True, help="names the result folder")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--effort", default="high")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument(
        "--benchmarks", nargs="+", choices=BENCHMARKS, default=BENCHMARKS
    )
    parser.add_argument("--exercises", nargs="+", default=exercises.DEFAULT_EXERCISES)
    parser.add_argument("--as-configured", action="store_true")
    parser.add_argument("--download-mbps", type=float)
    parser.add_argument("--upload-mbps", type=float)
    return parser.parse_args()


def _manual_network(arguments: argparse.Namespace) -> dict | None:
    if arguments.download_mbps is None and arguments.upload_mbps is None:
        return None
    return {
        "source": "manual",
        "download_mbps": arguments.download_mbps,
        "upload_mbps": arguments.upload_mbps,
    }


def _records(arguments: argparse.Namespace):
    checkout = None
    if "tasks" in arguments.benchmarks:
        checkout = exercises.fetch(ROOT / ".cache")
    # Models alternate inside each run so load at one time of day does not land on one model.
    for run in range(1, arguments.runs + 1):
        for model in arguments.models:
            session = claude.Session(
                model, arguments.effort, not arguments.as_configured
            )
            if "stream" in arguments.benchmarks:
                yield _stamp("stream", run, session, stream.attempt(session))
            for exercise in arguments.exercises if checkout else []:
                result = exercises.attempt(checkout, exercise, session)
                yield _stamp("tasks", run, session, result)


def _stamp(benchmark: str, run: int, session: claude.Session, record: dict) -> dict:
    return {
        "benchmark": benchmark,
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "run": run,
        "model": session.model,
        "effort": session.effort,
        **record,
    }


def _progress(record: dict) -> None:
    fields = ("benchmark", "run", "model", "exercise", "passed", "duration_ms", "error")
    shown = [f"{key}={record[key]}" for key in fields if record.get(key) is not None]
    print(" ".join(shown), file=sys.stderr, flush=True)


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n")


def _append(path: Path, record: dict) -> None:
    with path.open("a") as file:
        file.write(json.dumps(record) + "\n")


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


if __name__ == "__main__":
    main()
