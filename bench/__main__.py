from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

from bench import claude, endpoint, environment, exercises, projects, stream, summary

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
DEFAULT_MODELS = ["claude-opus-5-5", "claude-fable-5-2"]
DEFAULT_EFFORTS = ["medium", "high"]
BENCHMARKS = ["stream", "tasks", "projects"]
SESSION_KEY = ("benchmark", "task", "model", "effort", "run")


def main() -> None:
    arguments = _arguments()
    output = _output(arguments)
    machine = _machine(arguments, output / "environment.json")
    records = [r for r in _read(output / "runs.jsonl") if not r.get("error")]
    (output / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    _stay_awake()
    done = {tuple(record[key] for key in SESSION_KEY) for record in records}
    for record in _records(arguments, done):
        records.append(record)
        with (output / "runs.jsonl").open("a") as file:
            file.write(json.dumps(record) + "\n")
        _progress(record)
    report = summary.render(output.name.replace("_", ", "), machine, records)
    (output / "summary.md").write_text(report)
    print(report)


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python3 -m bench")
    add = parser.add_argument
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument(
        "--label", help="names a new result folder; describe the machine"
    )
    target.add_argument("--resume", type=Path, help="result folder to finish or repair")
    add(
        "--models",
        nargs="+",
        default=DEFAULT_MODELS,
        help="as the CLI or gateway names them",
    )
    add("--efforts", nargs="+", default=DEFAULT_EFFORTS)
    add("--runs", type=int, default=3, help="repeats per model and effort")
    add("--benchmarks", nargs="+", choices=BENCHMARKS, default=BENCHMARKS)
    add("--exercises", nargs="+", default=exercises.DEFAULT_EXERCISES)
    names = list(projects.PROJECTS)
    add("--projects", nargs="+", choices=names, default=names)
    add(
        "--as-configured",
        action="store_true",
        help="keep user settings, plugins, hooks, MCP",
    )
    add(
        "--provider",
        choices=endpoint.PROVIDERS,
        help="when a gateway or settings file hides it",
    )
    add("--region", help="provider region, when it is not in the environment")
    add("--download-mbps", type=float, help="when the network cannot be measured")
    add("--upload-mbps", type=float)
    return parser.parse_args()


def _output(arguments: argparse.Namespace) -> Path:
    if arguments.resume:
        return arguments.resume.resolve(strict=True)
    today = datetime.now(timezone.utc).date().isoformat()
    output = ROOT / "results" / f"{today}_{arguments.label}"
    if output.exists():
        sys.exit(
            f"{output} already exists, pass it to --resume or choose another --label"
        )
    output.mkdir(parents=True)
    return output


def _machine(arguments: argparse.Namespace, path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    manual = None
    if arguments.download_mbps is not None or arguments.upload_mbps is not None:
        speeds = (arguments.download_mbps, arguments.upload_mbps)
        manual = dict(
            zip(("source", "download_mbps", "upload_mbps"), ("manual", *speeds))
        )
    machine = environment.collect(manual)
    machine["config"] = "as-configured" if arguments.as_configured else "isolated"
    machine["route"] = endpoint.route(os.environ, arguments.provider, arguments.region)
    machine["endpoint"] = endpoint.measure(os.environ, machine["route"])
    path.write_text(json.dumps(machine, indent=2) + "\n")
    return machine


def _stay_awake() -> None:
    if shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])


def _records(arguments: argparse.Namespace, done: set):
    # Models and efforts alternate inside each run so load at one time of day is shared.
    for run in range(1, arguments.runs + 1):
        for model in arguments.models:
            for effort in arguments.efforts:
                session = claude.Session(model, effort, not arguments.as_configured)
                for benchmark, task, attempt in _attempts(arguments):
                    if (benchmark, task, model, effort, run) in done:
                        continue
                    hour = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")
                    stamp = dict(
                        zip(SESSION_KEY, (benchmark, task, model, effort, run))
                    )
                    yield {**stamp, "hour_utc": hour, **attempt(session)}


def _attempts(arguments: argparse.Namespace):
    if "stream" in arguments.benchmarks:
        yield "stream", "", stream.attempt
    if "tasks" in arguments.benchmarks:
        for exercise in arguments.exercises:
            yield "tasks", exercise, partial(exercises.attempt, CACHE, exercise)
    if "projects" in arguments.benchmarks:
        for name in arguments.projects:
            yield "projects", name, partial(projects.attempt, CACHE, name)


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def _progress(record: dict) -> None:
    fields = (*SESSION_KEY, "passed", "total", "error")
    shown = [
        f"{key}={record[key]}" for key in fields if record.get(key) not in (None, "")
    ]
    shown.append(f"wall_ms={record['harness_wall_ms']}")
    print(" ".join(shown), file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
