# ai-benchmark

Speed benchmark for Claude Code across machines, networks and models, with results kept in the repo.

## Commands

- `python3 -m unittest discover -s tests -t .` runs the tests. Run it before finishing.
- `python3 -m bench --label <label>` runs the benchmark. It starts paid model sessions, so do not run it unless asked.

## Stack

- Python 3.9 or newer, standard library only. Do not add dependencies.

## Layout

- `bench/__main__.py` entry point: parse arguments, wire, write results
- `bench/claude.py` adapter for the `claude` CLI
- `bench/environment.py` machine and network facts
- `bench/exercises.py`, `bench/stream.py` one module per benchmark
- `bench/summary.py` pure rendering of the summary
- `results/<date>_<label>/` recorded runs. Never edit these by hand.

## Rules

- Results must hold no personal information: no hostnames, usernames, IP addresses, session identifiers, file paths or model responses. A new field in `claude.to_record` or `environment.collect` needs a check against this list.
- Record raw values in the `.jsonl` files and derive figures in `summary.py`.
- Changing a prompt, the pinned task set commit or the session flags makes old and new results incomparable. Say so in the commit.
- Limits: 40 lines per function, 300 lines per file.
