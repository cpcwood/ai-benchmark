# ai-benchmark

Records how fast Claude Code is on a given machine, network and model. It drives the `claude` CLI headless and needs only `python3` 3.9+ and `git`.

```sh
python3 -m bench --label apple-m5-32gb
```

This writes `summary.md`, `runs.jsonl` and `environment.json` to `results/<date>_<label>/`. `runs.jsonl` has one line per session with the CLI's own timings and token usage, plus offsets for every turn, content block and tool call, the gaps between streamed chunks and every API retry. The default is Opus 5.5 and Fable 5.2 at medium and high effort, three runs each: 72 paid sessions. `--help` lists the options.

Keep the machine awake until it finishes. A session interrupted by sleep is recorded as `suspended`, and `--resume results/<folder>` reruns every failed or missing session.

Sessions ignore user settings, plugins, hooks and MCP servers unless `--as-configured` is passed. Behind an LLM gateway, export `ANTHROPIC_BASE_URL` and the credential, or pass `--as-configured`.

For Bedrock or Vertex, export the provider variables in the shell, since isolated sessions do not read them from user settings. `environment.json` records the provider, its region and connection timings to the endpoint, never its address. Pass `--provider` and `--region` when a gateway hides them.

| Benchmark | What runs |
| --- | --- |
| stream | One 800 word answer with tools off |
| tasks | Exercism exercises from [Aider polyglot](https://github.com/Aider-AI/polyglot-benchmark), one session each |
| projects | A Mustache renderer and a JSON Schema draft 7 validator, written from scratch and scored on the official [Mustache](https://github.com/mustache/spec) and [JSON Schema](https://github.com/json-schema-org/JSON-Schema-Test-Suite) test suites |

## Results

| Date | Machine | Summary |
| --- | --- | --- |
| 2026-12-09 | Apple M5, 32 GB, on battery. macOS 26.6.2, with 14 of 72 sessions rerun on 27.2.1 | [summary](results/2026-12-09_apple-m5-32gb/summary.md) |
