"""Render Bifrost provider aliases and credential references."""
import json

from ..settings import LOCAL_PROVIDERS, DEFAULT_MODELS, PROVIDERS, numbered_models


def render(root, values):
    config = json.loads((root / "gateways/bifrost/config.json").read_text())
    for provider, key in LOCAL_PROVIDERS.items():
        config["providers"][provider]["keys"][0]["models"] = [values[key]]
    config["providers"]["limited"]["keys"][0]["aliases"]["limited"] = values["LOCAL_CHAT_2_MODEL_ID"]
    deployments = [(alias, f"{provider}_MODEL", f"{provider}_API_KEY", prefix, host)
                   for provider, (alias, prefix, host) in PROVIDERS.items()]
    deployments.extend(numbered_models(values))
    for alias, model_var, key_var, prefix, _ in deployments:
        provider = model_var.split("_", 1)[0]
        model = values.get(model_var) or DEFAULT_MODELS[provider]
        base = "anthropic" if provider == "ANTHROPIC" else "openai"
        entry = {
            "keys": [{"name": alias, "value": f"env.{key_var}",
                      "models": [alias], "aliases": {alias: model.removeprefix(prefix)}, "weight": 1}],
            "network_config": {"max_retries": 0},
        }
        if alias != base:
            entry["custom_provider_config"] = {"base_provider_type": base}
        if provider == "GEMINI":
            entry["network_config"]["base_url"] = "https://generativelanguage.googleapis.com/v1beta/openai"
            entry["custom_provider_config"]["request_path_overrides"] = {
                "chat_completion": "/chat/completions"}
        config["providers"][alias] = entry
    # Bifrost denies providers and keys not explicitly granted to a virtual key.
    config["governance"]["virtual_keys"][0]["provider_configs"] = [
        {"provider": name, "allowed_models": ["*"], "key_ids": ["*"]}
        for name in config["providers"]
    ]
    return json.dumps(config, indent=2) + "\n"
