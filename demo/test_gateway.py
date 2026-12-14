"""Check Bifrost's provider prefixes, integration endpoint, and fallback payload."""
import unittest
from unittest.mock import patch

from demo.gateway import URLS, chat
from demo.readiness import check_ready


class BifrostTests(unittest.TestCase):
    def test_protocol_paths_and_aliases(self):
        for protocol, path in (("openai", "/v1/chat/completions"),
                               ("anthropic", "/anthropic/v1/messages")):
            with self.subTest(protocol=protocol), patch("demo.gateway.request") as request:
                chat(URLS["bifrost"], "openai_2", "hello", protocol=protocol)
                base, actual_path, payload = request.call_args.args
                self.assertEqual(base, URLS["bifrost"])
                self.assertEqual(actual_path, path)
                self.assertEqual(payload["model"], "openai_2/openai_2")
                self.assertEqual(payload["messages"], [{"role": "user", "content": "hello"}])

    def test_failover_targets_openai(self):
        with patch("demo.gateway.request") as request:
            chat(URLS["bifrost"], "failover", "hello")
        payload = request.call_args.args[2]
        self.assertEqual(payload["model"], "unavailable/demo-unavailable")
        self.assertEqual(payload["fallbacks"], ["openai/openai"])

    def test_readiness_routes_only_to_local_provider(self):
        with patch("demo.readiness.request", return_value=(
                200, {"choices": [{"message": {"content": "ok"}}]}, {}, 0)) as request:
            check_ready("bifrost")
        self.assertEqual(request.call_args.args[2]["model"], "instruct/instruct")
