# 2026-12-09, apple-m5-32gb

| Field | Value |
| --- | --- |
| os | macOS-26.6.2-arm64-arm-64bit |
| chip | Apple M5 |
| machine_model | Mac17,2 |
| cores | 10 |
| performance_cores | 4 |
| efficiency_cores | 6 |
| memory_gb | 32 |
| power | on_battery: True, low_power_mode: False |
| load_average_1m | 2.23 |
| python | 3.9.6 |
| claude_code | 2.1.339 |
| network | source: networkQuality, download_mbps: 132.7, upload_mbps: 100.7, base_rtt_ms: 11.2, responsiveness_rpm: 376, download_flows: 9, upload_flows: 8 |
| config | isolated |

## Stream: one long answer, tools off

| Model | Effort | Runs | Startup ms | First token ms | Tokens/s | Thinking % | Total s | Longest gap ms | Retries | Cut turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5-5 | medium | 3/3 | 72 | 791 | 108.6 | 1 | 21.2 (20.9-22.2) | n/a | n/a | 0 |
| claude-opus-5-5 | high | 3/3 | 74 | 921 | 106.4 | 2 | 21.1 (20.6-24.3) | n/a | n/a | 0 |
| claude-fable-5-2 | medium | 3/3 | 74 | 773 | 104.3 | 0 | 18.1 (16.4-18.1) | n/a | n/a | 0 |
| claude-fable-5-2 | high | 3/3 | 70 | 789 | 107.0 | 2 | 17.3 (17.1-18.5) | n/a | n/a | 0 |

## Tasks: short exercises, one session each

| Model | Effort | Passed | Runs | Wall s | Model s | Tool s | Turns | Turn first token ms | Tokens/s | Output tokens | Thinking % | USD per run | Longest gap ms | Retries | Cut turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5-5 | medium | 9/9 | 9/9 | 13.6 (10.7-17.6) | 13.1 | 0.3 | 4 | 1160 | 112.9 | 1379 | 0 | 0.12 | n/a | n/a | 0 |
| claude-opus-5-5 | high | 9/9 | 9/9 | 15.6 (13.5-25.9) | 15.2 | 0.3 | 4 | 864 | 109.6 | 1853 | 6 | 0.14 | n/a | n/a | 0 |
| claude-fable-5-2 | medium | 9/9 | 9/9 | 14.5 (10.7-24.9) | 14.0 | 0.3 | 5 | 604 | 115.6 | 1647 | 0 | 0.26 | n/a | n/a | 0 |
| claude-fable-5-2 | high | 9/9 | 9/9 | 16.3 (11.2-20.1) | 15.8 | 0.3 | 4 | 708 | 112.0 | 1750 | 12 | 0.28 | n/a | n/a | 0 |

## Projects: built against official test suites

| Project | Model | Effort | Cases passed | Runs | Wall s | Model s | Tool s | Turns | Turn first token ms | Tokens/s | Output tokens | Thinking % | USD per run | Longest gap ms | Retries | Cut turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| json-schema | claude-opus-5-5 | medium | 100.0% | 3/3 | 45.7 (42.7-53.0) | 45.1 | 0.4 | 6 | 746 | 124.5 | 5732 | 19 | 0.23 | n/a | n/a | 0 |
| json-schema | claude-opus-5-5 | high | 100.0% | 3/3 | 61.8 (59.0-64.0) | 60.9 | 0.4 | 7 | 842 | 121.3 | 7318 | 21 | 0.32 | n/a | n/a | 0 |
| json-schema | claude-fable-5-2 | medium | 100.0% | 3/3 | 51.1 (50.5-84.4) | 50.5 | 0.4 | 6 | 562 | 115.3 | 5736 | 24 | 0.58 | n/a | n/a | 0 |
| json-schema | claude-fable-5-2 | high | 100.0% | 3/3 | 75.6 (57.5-84.4) | 74.8 | 0.4 | 5 | 648 | 109.8 | 8216 | 36 | 0.62 | n/a | n/a | 0 |
| mustache | claude-opus-5-5 | medium | 100.0% | 3/3 | 29.6 (28.0-36.0) | 29.1 | 0.4 | 5 | 874 | 115.0 | 3214 | 13 | 0.15 | n/a | n/a | 0 |
| mustache | claude-opus-5-5 | high | 100.0% | 3/3 | 48.5 (43.1-53.2) | 47.8 | 0.4 | 6 | 743 | 109.9 | 4929 | 38 | 0.21 | n/a | n/a | 0 |
| mustache | claude-fable-5-2 | medium | 100.0% | 3/3 | 35.5 (34.3-36.4) | 35.0 | 0.3 | 4 | 707 | 107.2 | 3849 | 27 | 0.33 | n/a | n/a | 0 |
| mustache | claude-fable-5-2 | high | 100.0% | 3/3 | 73.1 (43.3-74.8) | 72.6 | 0.4 | 5 | 630 | 98.5 | 4783 | 36 | 0.57 | n/a | n/a | 1 |

Medians over successful runs, with the range in brackets. Model s is time spent waiting on the API and Tool s is time blocked on tools. Startup ms runs from process start to the first API request. Turn first token ms is the median over every turn in the group. Stream tokens/s is measured after the first token; elsewhere it is output tokens over Model s. USD is the list price the CLI reports. Longest gap ms is the longest wait between streamed chunks outside thinking. Retries and Cut turns are totals over all runs: API retries the CLI reported and turns that ended with no stop reason.
