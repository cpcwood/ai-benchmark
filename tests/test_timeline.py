import json
import unittest

from bench import timeline


def stream(event, **extra):
    return {
        "type": "stream_event",
        "session_id": "example-session",
        "event": event,
        **extra,
    }


USAGE = {"input_tokens": 2, "cache_read_input_tokens": 900, "speed": "standard"}
EVENTS = [
    (
        120,
        {
            "type": "system",
            "subtype": "init",
            "cwd": "/Users/example/work",
            "claude_code_version": "2.1.339",
            "served_by_anthropic": True,
            "tools": ["Bash", "Read"],
            "mcp_servers": [],
        },
    ),
    (150, {"type": "system", "subtype": "status", "status": "requesting"}),
    (900, stream({"type": "message_start", "message": {"usage": USAGE}}, ttft_ms=750)),
    (
        910,
        stream(
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {
                    "type": "tool_use",
                    "name": "Bash",
                    "id": "toolu_example",
                },
            }
        ),
    ),
    (920, stream({"type": "content_block_delta", "index": 0, "delta": {}})),
    (930, stream({"type": "content_block_delta", "index": 0, "delta": {}})),
    (940, stream({"type": "content_block_stop", "index": 0})),
    (
        950,
        stream(
            {
                "type": "message_delta",
                "delta": {"stop_reason": "tool_use"},
                "usage": {"output_tokens": 40},
            }
        ),
    ),
    (960, stream({"type": "message_stop"})),
    (
        1500,
        {
            "type": "user",
            "tool_use_result": {"stdout": "secret output"},
            "message": {
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_example",
                        "is_error": False,
                    }
                ]
            },
        },
    ),
    (
        1600,
        {
            "type": "result",
            "session_id": "example-session",
            "uuid": "example-uuid",
            "result": "model response text",
            "credential_expires_at": "2026-01-01T00:00:00.000Z",
            "subtype": "success",
            "duration_ms": 1480,
            "usage": {"output_tokens": 40, "service_tier": "standard"},
            "modelUsage": {
                "arn:aws:bedrock:us-east-1:123456789012:profile/example": {
                    "canonicalModel": "claude-fable-5-2",
                    "costUSD": 0.01,
                }
            },
            "permission_denials": [
                {
                    "tool_name": "mcp__internal-server__query",
                    "tool_input": {"path": "/Users/example"},
                }
            ],
        },
    ),
]


class ParseTest(unittest.TestCase):
    def setUp(self):
        self.parsed = timeline.parse(EVENTS)

    def test_records_one_turn_with_its_offsets_usage_and_blocks(self):
        (turn,) = self.parsed["turns"]

        self.assertEqual(turn["request_ms"], 150)
        self.assertEqual(turn["start_ms"], 900)
        self.assertEqual(turn["end_ms"], 960)
        self.assertEqual(turn["cli_ttft_ms"], 750)
        self.assertEqual(turn["stop_reason"], "tool_use")
        self.assertEqual(turn["usage"]["output_tokens"], 40)
        self.assertEqual(turn["usage"]["cache_read_input_tokens"], 900)
        block = {
            "type": "tool_use",
            "tool": "Bash",
            "start_ms": 910,
            "end_ms": 940,
            "chunks": 2,
            "max_gap_ms": 10,
            "median_gap_ms": 10,
            "result_ms": 1500,
            "failed": False,
        }
        self.assertEqual(turn["blocks"], [block])

    def test_keeps_result_numbers_and_known_labels(self):
        cli = self.parsed["cli"]

        self.assertEqual(cli["duration_ms"], 1480)
        self.assertEqual(cli["usage"]["service_tier"], "standard")
        self.assertEqual(
            cli["modelUsage"], [{"canonicalModel": "claude-fable-5-2", "costUSD": 0.01}]
        )

    def test_counts_session_tools_without_naming_them(self):
        session = self.parsed["session"]

        self.assertEqual(session["tools"], 2)
        self.assertEqual(session["claude_code_version"], "2.1.339")
        self.assertTrue(session["served_by_anthropic"])

    def test_leaves_out_identifiers_paths_text_and_deployment_names(self):
        published = json.dumps(self.parsed)

        for private in (
            "example",
            "secret",
            "response text",
            "arn:aws",
            "internal-server",
            "2026-01",
        ):
            self.assertNotIn(private, published)
        self.assertEqual(self.parsed["cli"]["permission_denials"], ["mcp"])

    def test_ignores_events_from_subagents(self):
        nested = stream({"type": "message_stop"}, parent_tool_use_id="toolu_example")

        self.assertEqual(timeline.parse([(10, nested)])["turns"], [])

    def test_survives_a_block_event_with_no_open_turn(self):
        stray = stream({"type": "content_block_delta", "index": 0, "delta": {}})

        self.assertEqual(timeline.parse([(10, stray)])["turns"], [])

    def test_records_api_retries_with_a_known_error_category(self):
        retry = {
            "type": "system",
            "subtype": "api_retry",
            "session_id": "example-session",
            "attempt": 1,
            "max_retries": 10,
            "retry_delay_ms": 2000,
            "error_status": 429,
            "error": "rate_limit",
        }
        unknown = {**retry, "attempt": 2, "error": "gateway.internal.example refused"}

        retries = timeline.parse([(300, retry), (2400, unknown)])["retries"]

        first = {
            "at_ms": 300,
            "attempt": 1,
            "max_retries": 10,
            "retry_delay_ms": 2000,
            "error_status": 429,
            "error": "rate_limit",
        }
        self.assertEqual(
            retries, [first, {**first, "at_ms": 2400, "attempt": 2, "error": "other"}]
        )

    def test_keeps_a_turn_that_was_cut_off_by_the_next_one(self):
        start = stream({"type": "message_start", "message": {"usage": {}}})
        events = [(100, start), (500, start), (900, stream({"type": "message_stop"}))]

        cut, finished = timeline.parse(events)["turns"]

        self.assertEqual((cut["end_ms"], cut["interrupted"]), (500, True))
        self.assertNotIn("interrupted", finished)
