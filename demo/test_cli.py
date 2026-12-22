"""Keep comparison results separate and fail before calls for configuration gaps."""
import argparse
import base64
import os
import contextlib
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

from demo import cli, commands, gateway, test_models_client


class ComparisonTests(unittest.TestCase):
    @patch.dict(os.environ, GATEWAY_KEY="sk-bf-client", OPENAI_API_KEY="provider-secret")
    def test_native_auth_for_chat_and_multipart(self):
        basic = base64.b64encode(b"demo:sk-bf-client").decode()
        for name, headers in {
            "litellm": {"Authorization": "Bearer sk-bf-client"},
            "praxis": {"Authorization": "Basic " + basic},
            "bifrost": {"x-bf-vk": "sk-bf-client"},
        }.items():
            with self.subTest(name=name):
                self.assertEqual(gateway.auth_headers(cli.URLS[name]), headers)
                req = test_models_client.native_request(name, "asr", b"sample")
                for header, value in headers.items():
                    self.assertEqual(req.get_header(header.capitalize()), value)

    @patch.dict(os.environ, GATEWAY_KEY="sk-bf-client", OPENAI_API_KEY="provider-secret")
    def test_providers_show_full_gateway_header_only_in_request(self):
        body = {"choices": [{"message": {"content": "ok"}}]}
        for name, base in cli.URLS.items():
            args = argparse.Namespace(gateway=name, models=["openai"], prompt="hello")
            with patch("demo.gateway.request", return_value=(200, body, {}, 0.1)), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                commands.run_providers(args)
            preview, response = output.getvalue().split("HTTP 200")
            for header, value in gateway.auth_headers(base).items():
                self.assertIn(f"{header}: {value}\n{{", preview)
                self.assertNotIn(value, response)
            self.assertNotIn("Gateway key sent", response)
            self.assertNotIn("provider-secret", output.getvalue())

    def test_local_failover_shows_each_gateway_and_routed_payload(self):
        body = {"choices": [{"message": {"content": "ok"}}]}
        for gateway in cli.URLS:
            argv = ["demo", "failover", "--gateway", gateway, "--model", commands.SECOND_CHAT]
            with self.subTest(gateway=gateway), patch("sys.argv", argv), \
                    contextlib.redirect_stdout(io.StringIO()) as output, \
                    patch("demo.gateway.request", return_value=(200, body, {}, 0.1)) as request:
                cli.run()
                payload = request.call_args.args[2]
                if gateway == "bifrost":
                    self.assertEqual(payload["fallbacks"], [f"chat_2/{commands.SECOND_CHAT}"])
                else:
                    self.assertEqual(payload["model"], "local-failover")
                self.assertEqual(output.getvalue().count(f"--- {gateway} ---"), 1)
                self.assertIn(json.dumps(payload, indent=2), output.getvalue())

    def test_limit_preview_keeps_the_full_prompt_on_the_wire(self):
        with patch("sys.argv", ["demo", "limits"]), contextlib.redirect_stdout(io.StringIO()) as output, \
                patch("demo.gateway.request", return_value=(429, {}, {}, 0.1)) as request:
            cli.run()
        self.assertEqual(request.call_args.args[2]["messages"][0]["content"], "hello " * 300)
        self.assertIn("characters omitted", output.getvalue())
        self.assertIn("PASS: HTTP 429", output.getvalue())

    def test_translation_logs_routed_request_and_response_format(self):
        body = {"type": "message", "content": [{"type": "text", "text": "ok"}]}
        argv = ["demo", "translate", "--gateway", "bifrost", "--model", "qwen3.5-2b", "--prompt", "hello"]
        with patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()) as output, \
                patch("demo.gateway.request", return_value=(200, body, {}, 0.1)) as request:
            cli.run()
        log = output.getvalue()
        base, path, payload = request.call_args.args
        self.assertIn(f"POST {base}{path}", log)
        self.assertIn(json.dumps(payload, indent=2), log)
        self.assertIn("type=message | content blocks=text", log)
        self.assertNotIn("Authorization", log)

    def test_standalone_chat_labels_each_gateway(self):
        result = 200, {"choices": [{"message": {"content": "ok"}}]}, {}, 0.1
        for gateway in cli.URLS:
            with self.subTest(gateway=gateway), patch("sys.argv", ["demo", "chat", "--gateway", gateway]), \
                    patch.object(commands, "chat", return_value=result), contextlib.redirect_stdout(io.StringIO()) as output:
                cli.run()
                self.assertTrue(output.getvalue().startswith(f"\n--- {gateway} ---\nHTTP 200"))

    def test_guided_demo_defaults_to_local_chat_on_all_gateways(self):
        with patch("sys.argv", ["demo"]):
            args = cli.parse_args()
        self.assertEqual(args.command, "compare")
        self.assertEqual(args.model, "qwen3-0.6b")
        self.assertIsNone(args.gateway)
        calls = []

        def respond(base, model, prompt, protocol="openai"):
            calls.append((base, model, protocol))
            body = ({"type": "message", "content": [{"type": "text", "text": "ok"}]}
                    if protocol == "anthropic" else {"choices": [{"message": {"content": "ok"}}]})
            return 200, body, {}, 0.1

        with patch.object(commands, "chat", side_effect=respond), contextlib.redirect_stdout(io.StringIO()):
            commands.run_compare(args)
        self.assertEqual(calls, [(url, "qwen3-0.6b", "openai") for url in cli.URLS.values()])

    def test_live_walkthrough_can_target_one_gateway(self):
        with patch("sys.argv", ["demo", "--model", "openai", "--gateway", "praxis"]):
            args = cli.parse_args()
        with patch.object(commands, "run_chat") as chat, patch.object(commands, "run_translate") as translate, \
                contextlib.redirect_stdout(io.StringIO()):
            commands.run_compare(args)
        for action in (chat, translate):
            action.assert_called_once()
            self.assertEqual(action.call_args.args[0].gateway, "praxis")
            self.assertEqual(action.call_args.args[0].model, "openai")

    def test_unavailable_gateway_explains_how_to_start_it(self):
        args = argparse.Namespace(gateway="praxis", model="qwen3-0.6b", prompt="hello")
        with patch.object(commands, "chat", side_effect=URLError("refused")), \
                contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(ValueError, "bash podman-up.sh praxis-ai"):
            commands.run_compare(args)

    def test_provider_defaults_do_not_call_optional_providers(self):
        for gateway in cli.URLS:
            with self.subTest(gateway=gateway), \
                    patch("sys.argv", ["demo", "providers", "--gateway", gateway]):
                args = cli.parse_args()
                self.assertEqual(args.models, ["openai"])
                self.assertEqual(args.model, "openai")

    def test_default_outputs_do_not_overwrite_the_other_gateway(self):
        paths = []
        for gateway in cli.URLS:
            with patch("sys.argv", ["demo", "benchmark", "--gateway", gateway]):
                paths.append(cli.parse_args().output)
        self.assertEqual(len(set(paths)), len(cli.URLS))
        with patch("sys.argv", ["demo", "benchmark", "--output", "custom.jsonl"]):
            self.assertEqual(cli.parse_args().output, "custom.jsonl")

    def test_unconfigured_provider_fails_before_any_provider_call(self):
        args = argparse.Namespace(gateway="praxis", models=["openai", "anthropic"])
        with patch.object(commands, "chat") as chat, self.assertRaisesRegex(ValueError, "not configured"):
            commands.run_providers(args)
        chat.assert_not_called()

    def test_numbered_aliases_can_be_compared(self):
        with patch("sys.argv", ["demo", "providers", "--models", "openai", "openai_2", "google_3"]):
            self.assertEqual(cli.parse_args().models, ["openai", "openai_2", "google_3"])

    def test_numbered_anthropic_alias_is_also_unavailable_on_praxis(self):
        args = argparse.Namespace(gateway="praxis", models=["openai_2", "anthropic_2"])
        with patch.object(commands, "chat") as chat, self.assertRaisesRegex(ValueError, "not configured"):
            commands.run_providers(args)
        chat.assert_not_called()

    @patch("demo.commands.time.sleep")
    def test_limits_require_429_on_each_gateway(self, sleep):
        for gateway in cli.URLS:
            for status in (200, 429, 502):
                with self.subTest(gateway=gateway, status=status), contextlib.redirect_stdout(io.StringIO()), \
                        patch("demo.gateway.request", return_value=(status, {}, {}, 0.1)) as request:
                    args = argparse.Namespace(gateway=gateway)
                    if status == 429:
                        commands.run_limits(args)
                    else:
                        with self.assertRaisesRegex(ValueError, "Expected"):
                            commands.run_limits(args)
                    base, _, payload = request.call_args.args
                    self.assertEqual(base, cli.URLS[gateway])
                    self.assertEqual(payload["model"], "limited/limited" if gateway == "bifrost" else "limited")

    @patch("demo.commands.time.sleep")
    def test_bifrost_charges_usage_before_rejecting_follow_up(self, sleep):
        first = (200, {"usage": {"total_tokens": 326}}, {}, 0.1)
        with patch.object(commands, "chat", side_effect=[first, (429, {}, {}, 0.1)]) as chat, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            commands.run_limits(argparse.Namespace(gateway="bifrost"))
        self.assertEqual(chat.call_count, 2)
        self.assertEqual(chat.call_args.args[2], "hello")
        self.assertIn("follow-up rejected", output.getvalue())
