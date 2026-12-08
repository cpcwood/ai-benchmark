import unittest

from bench import summary


def run(duration_api_ms, output_tokens, **overrides):
    record = {
        "model": "model-a",
        "effort": "high",
        "error": None,
        "duration_ms": duration_api_ms + 100,
        "duration_api_ms": duration_api_ms,
        "ttft_stream_ms": 500,
        "num_turns": 2,
        "input_tokens": 1000,
        "output_tokens": output_tokens,
        "cost_usd": 0.5,
        "passed": True,
    }
    return {**record, **overrides}


class TokensPerSecondTest(unittest.TestCase):
    def test_divides_output_tokens_by_api_seconds(self):
        self.assertEqual(summary.tokens_per_second(run(2000, 100)), 50)


class RenderTest(unittest.TestCase):
    def test_reports_medians_per_model(self):
        records = [run(1000, 100), run(2000, 100), run(4000, 100)]

        report = summary.render({"chip": "Example"}, records, [])

        self.assertIn(
            "| model-a | high | 3/3 | 500 | 50.0 | 2.0 | 100 | 1000 |", report
        )

    def test_leaves_failed_runs_out_of_medians_but_counts_them(self):
        records = [run(2000, 100), run(9000, 1, error="timeout", passed=False)]

        report = summary.render({}, [], records)

        self.assertIn(
            "| model-a | high | 1/2 | 1/2 | 2.1 | 1.0 | 2 | 50.0 | 1.0 |", report
        )

    def test_shows_missing_environment_values_as_unknown(self):
        report = summary.render({"network": None}, [], [])

        self.assertIn("| network | unknown |", report)
