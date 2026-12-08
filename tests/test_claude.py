import json
import unittest

from bench import claude

RAW = {
    "session_id": "example-session",
    "uuid": "example-uuid",
    "result": "ok",
    "credential_expires_at": "2026-01-01T00:00:00.000Z",
    "is_error": False,
    "subtype": "success",
    "duration_ms": 733,
    "duration_api_ms": 664,
    "ttft_ms": 714,
    "ttft_stream_ms": 712,
    "time_to_request_ms": 65,
    "num_turns": 1,
    "total_cost_usd": 0.45,
    "permission_denials": [],
    "usage": {
        "input_tokens": 2,
        "cache_creation_input_tokens": 28457,
        "cache_read_input_tokens": 11959,
        "output_tokens": 4,
        "output_tokens_details": {"thinking_tokens": 0},
        "speed": "standard",
    },
    "modelUsage": {"claude-fable-5-2": {"provider": "firstParty"}},
}


class ToRecordTest(unittest.TestCase):
    def test_keeps_timings_and_token_counts(self):
        record = claude.to_record(json.dumps(RAW))

        self.assertEqual(record["duration_api_ms"], 664)
        self.assertEqual(record["ttft_stream_ms"], 712)
        self.assertEqual(record["input_tokens"], 40418)
        self.assertEqual(record["models_reported"], ["claude-fable-5-2"])
        self.assertEqual(record["providers"], ["firstParty"])
        self.assertIsNone(record["error"])

    def test_drops_identifiers_and_response_text(self):
        record = claude.to_record(json.dumps(RAW))

        for key in ("session_id", "uuid", "result", "credential_expires_at"):
            self.assertNotIn(key, record)

    def test_reports_the_failure_subtype(self):
        failed = {**RAW, "is_error": True, "subtype": "error_max_budget_usd"}

        record = claude.to_record(json.dumps(failed))

        self.assertEqual(record["error"], "error_max_budget_usd")

    def test_reports_output_that_is_not_json(self):
        self.assertEqual(claude.to_record("not json"), {"error": "unparseable_output"})
