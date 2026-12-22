"""Numbered deployments must keep aliases, credentials, and routes aligned."""
from pathlib import Path
import json
import tempfile
import unittest

from demo.config import render_configs
from demo.settings import LOCAL_PROVIDERS, local_settings, numbered_models, read_env


ROOT = Path(__file__).resolve().parent.parent


class ConfigTests(unittest.TestCase):
    def test_local_fallback_uses_the_configured_alias_not_the_provider_prefix(self):
        configs = render_configs(ROOT, {"LOCAL_CHAT_2_MODEL_ID": "local-custom"})
        self.assertIn('local-failover: ["local-custom"]', configs["litellm.yaml"])
        self.assertIn('upstream: local-failover\n            target_model: "local-custom"', configs["praxis.yaml"])

    def test_praxis_base_models_are_rendered_without_shell_interpolation(self):
        values = {"OPENAI_MODEL": 'openai/model: "quoted"', "GEMINI_MODEL": "gemini/custom"}
        rendered = render_configs(ROOT, values)["praxis.yaml"]
        self.assertNotIn("${PRAXIS_", rendered)
        self.assertIn('target_model: "model: \\"quoted\\""', rendered)
        self.assertIn('target_model: "custom"', rendered)
        self.assertIn('target_model: "gpt-4.1-mini"', render_configs(ROOT, {})["praxis.yaml"])

    def test_bifrost_aliases_keep_numbered_keys_and_native_models_aligned(self):
        values = {"OPENAI_MODEL": "openai/base", "OPENAI_API_KEY": "secret-base",
                  "OPENAI_API_KEY_2": "secret-second", "OPENAI_MODEL_12": "openai/other",
                  "ANTHROPIC_MODEL_2": "anthropic/claude-test",
                  "GEMINI_MODEL_4": "gemini/gemini-test"}
        rendered = render_configs(ROOT, values)["bifrost.json"]
        self.assertNotIn("secret-", rendered)
        providers = json.loads(rendered)["providers"]
        for alias, key_var, model in [
            ("openai", "OPENAI_API_KEY", "base"),
            ("openai_2", "OPENAI_API_KEY_2", "base"),
            ("openai_12", "OPENAI_API_KEY", "other"),
            ("anthropic_2", "ANTHROPIC_API_KEY", "claude-test"),
            ("google_4", "GEMINI_API_KEY", "gemini-test"),
        ]:
            with self.subTest(alias=alias):
                key = providers[alias]["keys"][0]
                self.assertEqual(key["value"], f"env.{key_var}")
                self.assertEqual(key["aliases"], {alias: model})
                self.assertEqual(key["models"], [alias])
        self.assertEqual(providers["anthropic_2"]["custom_provider_config"]["base_provider_type"], "anthropic")
        self.assertEqual(providers["google_4"]["custom_provider_config"]["request_path_overrides"],
                         {"chat_completion": "/chat/completions"})

    def test_numbered_settings_fall_back_independently_and_allow_gaps(self):
        values = {"OPENAI_MODEL": "openai/base", "OPENAI_API_KEY": "secret-base",
                  "OPENAI_API_KEY_2": "secret-second", "OPENAI_MODEL_12": "openai/other",
                  "OPENAI_API_KEY_3": "", "OPENAI_MODEL_3": "",
                  "OPENAI_MODEL_1": "ignored", "OPENAI_MODEL_02": "ignored"}
        entries = list(numbered_models(values))
        self.assertEqual([(entry[0], entry[1], entry[2]) for entry in entries], [
            ("openai_2", "OPENAI_MODEL", "OPENAI_API_KEY_2"),
            ("openai_12", "OPENAI_MODEL_12", "OPENAI_API_KEY"),
        ])
        configs = render_configs(ROOT, values)
        for config in configs.values():
            self.assertNotIn("secret-", config)
            self.assertNotIn("GENERATED_", config)
        self.assertIn("target_model: \"other\"", configs["praxis.yaml"])
        self.assertIn("env_var: OPENAI_API_KEY_2", configs["praxis.yaml"])
        self.assertIn("api_key: os.environ/OPENAI_API_KEY_2", configs["litellm.yaml"])

    def test_each_provider_has_matching_routes(self):
        values = {"OPENAI_MODEL_2": "openai/gpt-test",
                  "ANTHROPIC_MODEL_2": "anthropic/claude-test",
                  "GEMINI_MODEL_4": 'gemini/test: "quoted"'}
        configs = render_configs(ROOT, values)
        for alias in ("openai_2", "anthropic_2", "google_4"):
            self.assertIn(f"model_name: {alias}\n", configs["litellm.yaml"])
        praxis = configs["praxis.yaml"]
        self.assertNotIn("anthropic_2", praxis)
        for alias, key in (("openai_2", "OPENAI"), ("google_4", "GEMINI")):
            self.assertIn(f"model: {alias}\n            upstream: {alias}\n", praxis)
            self.assertIn(f"name: {alias}\n            header: Authorization\n"
                          f"            env_var: {key}_API_KEY\n", praxis)
            self.assertIn(f"name: {alias}\n            endpoints:", praxis)
        self.assertIn("x-demo-model: google_4", praxis)
        self.assertIn('target_model: "test: \\"quoted\\""', praxis)
        self.assertLess(praxis.index("x-demo-model: google_4"), praxis.index("request_remove:"))

    def test_missing_model_has_actionable_error_without_credentials(self):
        with self.assertRaisesRegex(ValueError, "Set OPENAI_MODEL_2 or OPENAI_MODEL"):
            render_configs(ROOT, {"OPENAI_API_KEY_2": "secret"})

    def test_native_limits_are_scoped_to_the_demo_alias(self):
        configs = render_configs(ROOT, {"LOCAL_CHAT_2_MODEL_ID": "custom-chat"})
        bifrost = json.loads(configs["bifrost.json"])
        self.assertIn({"name": "governance", "enabled": True}, bifrost["plugins"])
        governance = bifrost["governance"]
        limit, = governance["rate_limits"]
        self.assertEqual((limit["token_max_limit"], limit["token_reset_duration"]), (100, "1m"))
        self.assertEqual(governance["providers"], [{"name": "limited", "rate_limit_id": limit["id"]}])
        provider = bifrost["providers"]["limited"]
        self.assertEqual(provider["keys"][0]["aliases"], {"limited": "custom-chat"})
        self.assertEqual(provider["network_config"], bifrost["providers"]["chat_2"]["network_config"])
        praxis = configs["praxis.yaml"]
        rule = praxis.split("filter: token_rate_limit")[1].split("- filter:")[0]
        self.assertIn("x-demo-model: limited", rule)
        self.assertIn("strategy: input_plus_max_tokens", rule)
        self.assertIn("capacity: 100", rule)
        self.assertIn("window: 1m", rule)

    def test_local_model_names_are_used_by_each_gateway(self):
        configs = render_configs(ROOT, {key: f"custom-{role}" for role, key in LOCAL_PROVIDERS.items()})
        providers = json.loads(configs["bifrost.json"])["providers"]
        for role in LOCAL_PROVIDERS:
            name = f"custom-{role}"
            self.assertEqual(providers[role]["keys"][0]["models"], [name])
            self.assertIn(f'model_name: "{name}"', configs["litellm.yaml"])
            self.assertIn(f'model: "openai/{name}"', configs["litellm.yaml"])
            if role != "asr":
                self.assertIn(f'- model: "{name}"', configs["praxis.yaml"])
                self.assertIn(f'target_model: "{name}"', configs["praxis.yaml"])

    def test_legacy_settings_and_new_key_precedence(self):
        values = local_settings(ROOT, {"LOCAL_AUDIO_IMAGE": "old-image", "LOCAL_AUDIO_MODEL": "old",
                                       "LOCAL_ASR_MODEL_ID": "new"})
        self.assertEqual(values["LOCAL_ASR_IMAGE"], "old-image")
        self.assertEqual(values["LOCAL_ASR_MODEL_ID"], "new")

    def test_env_is_read_as_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "env"
            path.write_text("# comment\n\nOPENAI_MODEL_2=openai/test\n"
                            "OPENAI_API_KEY_2=$(do-not-run)=suffix\n")
            values = read_env(path)
        self.assertEqual(values["OPENAI_API_KEY_2"], "$(do-not-run)=suffix")
        self.assertEqual(list(numbered_models(values))[0][0], "openai_2")

    def test_gateway_auth_is_separate_from_provider_credentials(self):
        values = {"GATEWAY_KEY": "sk-bf-test-client", "OPENAI_API_KEY_2": "test-provider-secret", "OPENAI_MODEL": "openai/test"}
        configs = render_configs(ROOT, values)
        for secret in (values["GATEWAY_KEY"], values["OPENAI_API_KEY_2"]):
            self.assertNotIn(secret, "".join(configs.values()))
        self.assertIn("master_key: os.environ/GATEWAY_KEY", configs["litellm.yaml"])
        praxis = configs["praxis.yaml"]
        self.assertLess(praxis.index("filter: basic_auth"), praxis.index("filter: model_to_provider"))
        self.assertIn("env_var: GATEWAY_KEY", praxis)
        self.assertIn("strip_authorization: true", praxis)
        bifrost = json.loads(configs["bifrost.json"])
        self.assertTrue(bifrost["client"]["enforce_auth_on_inference"])
        key, = bifrost["governance"]["virtual_keys"]
        self.assertEqual(key["value"], "env.GATEWAY_KEY")
        self.assertEqual({entry["provider"] for entry in key["provider_configs"]},
                         set(bifrost["providers"]))

    def test_invalid_gateway_keys_fail_before_startup(self):
        for value in ("", "wrong-prefix", "sk-bf-", "sk-bf-two words", "sk-bf-tab\there", "sk-bf-café"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "GATEWAY_KEY"):
                render_configs(ROOT, {"GATEWAY_KEY": value})
