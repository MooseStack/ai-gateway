"""Check benchmark accounting and failure behavior without API calls."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from demo import benchmark
from demo import gateway


def response(text, tokens=10):
    return (200, {"model": "test", "choices": [{"message": {"content": text}}],
                  "usage": {"prompt_tokens": tokens, "completion_tokens": 5}}, {}, 0.1)


class BenchmarkTests(unittest.TestCase):
    def test_unreported_usage_is_not_counted_as_savings(self):
        for usage in (None, {}, {"prompt_tokens": -1}, {"prompt_tokens": 0}):
            with self.subTest(usage=usage), self.assertRaisesRegex(ValueError, "input token counts"):
                benchmark.input_reduction([{"variant": "original", "usage": {"prompt_tokens": 10}},
                                           {"variant": "compact", "usage": usage}])

    def test_openai_and_anthropic_response_text(self):
        self.assertEqual(gateway.answer(response("hello")[1]), "hello")
        self.assertEqual(gateway.answer({"content": [{"type": "text", "text": "hello"}]}), "hello")

    def test_failed_provider_is_not_scored_as_empty_answer(self):
        with self.assertRaisesRegex(ValueError, "HTTP 429"):
            gateway.require_success((429, {"error": "limited"}, {}, 0.1))

    def test_judge_rejects_invalid_score(self):
        for score in (True, "1", 2):
            with self.subTest(score=score), patch.object(benchmark, "complete", return_value=response(json.dumps({"score": score, "reason": "test"}))):
                with self.assertRaisesRegex(ValueError, "invalid verdict"):
                    benchmark.judge("unused", "test", "candidate")

    def test_bifrost_judge_routes_alias_and_preserves_system_rubric(self):
        verdict = response(json.dumps({"score": 1, "reason": "correct"}))
        with patch.object(gateway, "request", return_value=verdict) as request:
            benchmark.judge(gateway.URLS["bifrost"], "openai_2", "candidate")
        payload = request.call_args.args[2]
        self.assertEqual(payload["model"], "openai_2/openai_2")
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertEqual(json.loads(payload["messages"][1]["content"])["candidate"], "candidate")

    def test_benchmark_accounts_tokens_alternates_and_separates_judge(self):
        seen = []

        def chat(base, model, prompt):
            seen.append(prompt)
            return response(benchmark.FACTS, 100 if prompt == benchmark.ORIGINAL else 25)

        with tempfile.TemporaryDirectory() as directory:
            args = argparse.Namespace(model="test", judge_model="judge", gateway="litellm", runs=2,
                                      output=str(Path(directory) / "result.jsonl"))
            output = io.StringIO()
            with patch.object(benchmark, "chat", side_effect=chat), patch.object(benchmark, "judge", return_value={"score": 1, "reason": "correct", "usage": {"prompt_tokens": 999}}), contextlib.redirect_stdout(output):
                benchmark.benchmark(args, "unused")
            self.assertEqual(seen, [benchmark.ORIGINAL, benchmark.COMPACT, benchmark.COMPACT, benchmark.ORIGINAL])
            self.assertIn("75.0%", output.getvalue())
            rows = [json.loads(line) for line in Path(args.output).read_text().splitlines()]
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["usage"]["prompt_tokens"], 100)
            self.assertEqual(rows[0]["judge"]["usage"]["prompt_tokens"], 999)

    def test_judge_uses_the_gateway_under_test(self):
        args = argparse.Namespace(model="openai", judge_model="openai", gateway="praxis")
        with patch.object(benchmark, "chat", return_value=response(benchmark.FACTS)), \
                patch.object(benchmark, "judge", return_value={"score": 1}) as judge:
            row = benchmark.run_variant(args, "http://praxis-only:8080", 1, "compact", benchmark.COMPACT)
        judge.assert_called_once_with("http://praxis-only:8080", "openai", benchmark.FACTS)
        self.assertEqual(row["gateway"], "praxis")

    def test_quality_failure_still_saves_answers_for_review(self):
        with tempfile.TemporaryDirectory() as directory:
            args = argparse.Namespace(model="test", judge_model=None, gateway="litellm", runs=1,
                                      output=str(Path(directory) / "result.jsonl"))
            with patch.object(benchmark, "chat", return_value=response("wrong")), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError, "Quality check failed"):
                    benchmark.benchmark(args, "unused")
            self.assertEqual(len(Path(args.output).read_text().splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
