# ai-benchmark

Measures how fast Claude Code is on a given machine, network and model, and keeps the results as a dated record. It needs no Docker: it drives the `claude` CLI in headless mode and reads the timings the CLI reports.

## Benchmarks

| Name | What runs | What it shows |
| --- | --- | --- |
| stream | One long written answer with all tools switched off | Time to first token and output speed of the model and the network path |
| tasks | Coding exercises the agent solves and tests on its own | Wall time of real agent work, including turns and local tool calls |

The task set is the Python part of [Aider-AI/polyglot-benchmark](https://github.com/Aider-AI/polyglot-benchmark), pinned to one commit in `bench/exercises.py`. Each exercise is copied to a fresh temporary directory without its reference solution, and the result counts as passed only if its tests pass afterwards.

## Requirements

- `claude` (Claude Code) signed in or configured for a gateway
- `python3` 3.9 or newer, standard library only
- `git`
- macOS for the automatic network measurement (`networkQuality`); elsewhere pass the speeds by hand

## Run

```sh
python3 -m bench --label apple-m5-32gb
```

Results are written to `results/<date>_<label>/`. The label names the folder, so describe the machine and not its owner.

| Option | Default | Meaning |
| --- | --- | --- |
| `--models` | `claude-opus-5-5 claude-fable-5-2` | Model names as the CLI or gateway knows them |
| `--effort` | `high` | Effort level passed to every session |
| `--runs` | `3` | Repeats of every benchmark per model |
| `--benchmarks` | `stream tasks` | Which benchmarks to run |
| `--exercises` | `bowling forth poker wordy zipper` | Exercises used by `tasks` |
| `--as-configured` | off | Keep the machine's own Claude Code settings, see below |
| `--download-mbps`, `--upload-mbps` | measured | Network speed, when it cannot be measured |

A default run is 36 sessions and is billed like any other use of the models.

## Isolated and as-configured

By default every session skips user settings, plugins, hooks, skills and MCP servers, so two machines are compared on machine, network and model alone. `--as-configured` leaves the setup as it is, which measures what a normal session on that machine feels like.

Behind an LLM gateway, the gateway address and credential must reach the isolated session. Exported environment variables (`ANTHROPIC_BASE_URL` with `ANTHROPIC_AUTH_TOKEN` or `ANTHROPIC_API_KEY`) still apply. A gateway configured only in user settings does not, so export the variables or use `--as-configured`. Managed settings are expected to apply as well, but that has not been tested here.

## Reading the results

Each result folder holds `environment.json`, one `.jsonl` file per benchmark with a line per session, and `summary.md` with medians.

- Time to first token is the CLI's `ttft_stream_ms`: from session start to the first streamed content.
- Output tokens/s is output tokens divided by API time. It includes thinking tokens and the wait for the first token.
- API time per turn is the fairer figure for `tasks`, because the number of turns varies between runs.
- Input tokens grows with the size of the system prompt and tool definitions, so it shows how much a setup adds in `--as-configured` mode.

Compare runs made at a similar time of day, since provider load varies.

## What is recorded

Machine model, chip, cores, memory, operating system, Python and Claude Code versions, network speed, and per-session timings, token counts, cost and pass or fail. No hostnames, usernames, IP addresses, session identifiers, file paths or model responses are stored.

## Results

| Date | Machine | Models | Summary |
| --- | --- | --- | --- |
| 2026-12-08 | Apple M5, 32 GB, macOS 26.6.2 | Opus 5.5 and Fable 5.2 at high effort | [summary](results/2026-12-08_apple-m5-32gb/summary.md) |

## Development

```sh
python3 -m unittest discover -s tests -t .
```
