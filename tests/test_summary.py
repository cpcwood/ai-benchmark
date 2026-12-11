import unittest

from bench import summary


def run(benchmark, api_ms, **overrides):
    record = {
        "benchmark": benchmark,
        "task": "example",
        "model": "model-a",
        "effort": "high",
        "error": None,
        "passed": 1,
        "total": 1,
        "cli": {
            "duration_ms": api_ms + 500,
            "duration_api_ms": api_ms,
            "ttft_stream_ms": 500,
            "num_turns": 2,
            "total_cost_usd": 0.5,
            "usage": {
                "output_tokens": 100,
                "output_tokens_details": {"thinking_tokens": 25},
            },
        },
        "turns": [
            {
                "request_ms": 80,
                "cli_ttft_ms": 700,
                "end_ms": 1000,
                "stop_reason": "tool_use",
                "blocks": [
                    {"type": "thinking", "max_gap_ms": 4000},
                    {"type": "tool_use", "max_gap_ms": 120, "result_ms": 900},
                    {"type": "tool_use", "max_gap_ms": 60, "result_ms": 1300},
                ],
            },
            {
                "request_ms": 1400,
                "cli_ttft_ms": 900,
                "end_ms": 2000,
                "stop_reason": "end_turn",
                "blocks": [],
            },
        ],
        "retries": [{"attempt": 1}],
    }
    return {**record, **overrides}


class MetricTest(unittest.TestCase):
    def test_stream_rate_counts_time_after_the_first_token(self):
        self.assertEqual(summary.stream_rate(run("stream", 2000)), 50)

    def test_model_rate_divides_by_api_time(self):
        self.assertEqual(summary.model_rate(run("tasks", 4000)), 25)

    def test_tool_time_is_the_wait_for_the_last_tool_result_after_each_turn(self):
        self.assertEqual(summary.tool_s(run("tasks", 4000)), 0.3)

    def test_longest_gap_leaves_out_thinking_blocks(self):
        self.assertEqual(summary.longest_gap_ms(run("tasks", 4000)), 120)

    def test_cut_turns_are_those_with_no_stop_reason(self):
        record = run("tasks", 4000)
        record["turns"][1]["stop_reason"] = None

        self.assertEqual(summary.cut_turns(record), 1)


class RenderTest(unittest.TestCase):
    def test_stream_row_reports_medians_and_range(self):
        records = [run("stream", 1000), run("stream", 2000), run("stream", 4000)]

        report = summary.render("title", {}, records)

        row = "| model-a | high | 3/3 | 80 | 500 | 50.0 | 25 | 2.5 (1.5-4.5) | 120 | 3 | 0 |"
        self.assertIn(row, report)

    def test_task_row_leaves_failed_sessions_out_of_medians(self):
        records = [run("tasks", 2000), run("tasks", 9000, error="timeout", passed=0)]

        report = summary.render("title", {}, records)

        row = "| model-a | high | 1/2 | 1/2 | 2.5 (2.5-2.5) | 2.0 | 0.3 | 2 | 800 | 50.0 | 100 | 25 | 0.50 | 120 | 2 | 0 |"
        self.assertIn(row, report)

    def test_project_row_reports_share_of_cases_passed(self):
        records = [
            run("projects", 2000, passed=3, total=4),
            run("projects", 2000, total=0),
        ]

        report = summary.render("title", {}, records)

        self.assertIn("| example | model-a | high | 37.5% | 2/2 |", report)

    def test_shows_unrecorded_values_as_not_available(self):
        old = run("stream", 1000)
        del old["retries"]
        old["turns"][0]["blocks"] = []

        report = summary.render("title", {}, [old])

        self.assertIn("| 1.5 (1.5-1.5) | n/a | n/a | 0 |", report)

    def test_shows_missing_environment_values_as_unknown(self):
        report = summary.render("title", {"network": None}, [])

        self.assertIn("| network | unknown |", report)

    def test_leaves_out_benchmarks_that_did_not_run(self):
        report = summary.render("title", {}, [run("stream", 1000)])

        self.assertNotIn("## Tasks", report)
