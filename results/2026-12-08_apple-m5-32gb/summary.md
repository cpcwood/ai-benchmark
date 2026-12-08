# Results

## Environment

| Field | Value |
| --- | --- |
| os | macOS-26.6.2-arm64-arm-64bit |
| chip | Apple M5 |
| machine_model | Mac17,2 |
| cores | 10 |
| memory_gb | 32 |
| python | 3.9.6 |
| claude_code | 2.1.337 |
| network | source: networkQuality, download_mbps: 54.8, upload_mbps: 117.8, base_rtt_ms: 10.6 |
| config | isolated |

## Stream

| Model | Effort | Runs | Time to first token (ms) | Output tokens/s | API time (s) | Output tokens | Input tokens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5-5 | high | 3/3 | 757 | 109.4 | 24.2 | 2619 | 3142 |
| claude-fable-5-2 | high | 3/3 | 739 | 98.2 | 17.7 | 1736 | 4498 |

## Tasks

| Model | Effort | Runs | Passed | Wall time (s) | API time per turn (s) | Turns | Output tokens/s | Cost (USD, total) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5-5 | high | 15/15 | 15/15 | 13.6 | 3.3 | 4 | 115.7 | 1.93 |
| claude-fable-5-2 | high | 15/15 | 15/15 | 13.6 | 3.2 | 4 | 111.4 | 4.07 |

Timings and token counts are medians over successful runs.
