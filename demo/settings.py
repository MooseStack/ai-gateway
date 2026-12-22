"""Read provider settings as data; resolve numbered deployment aliases."""
from pathlib import Path
import re


LOCAL_PREFIXES = {
    "chat-1": "LOCAL_CHAT_1",
    "chat-2": "LOCAL_CHAT_2",
    "asr": "LOCAL_ASR",
    "embedding": "LOCAL_EMBEDDING",
}
LEGACY_ROLES = {"chat-1": "INSTRUCT", "chat-2": "LARGE", "asr": "AUDIO", "embedding": "EMBEDDING"}
LOCAL_PROVIDERS = {role.replace("-", "_"): prefix + "_MODEL_ID"
                   for role, prefix in LOCAL_PREFIXES.items()}
CHAT_PROVIDERS = {name: key for name, key in LOCAL_PROVIDERS.items() if name.startswith("chat_")}

DEFAULT_MODELS = {
    "OPENAI": "openai/gpt-4.1-mini",
    "ANTHROPIC": "anthropic/claude-sonnet-4-5",
    "GEMINI": "gemini/gemini-2.5-flash",
}

PROVIDERS = {
    "OPENAI": ("openai", "openai/", "api.openai.com"),
    "ANTHROPIC": ("anthropic", "anthropic/", None),
    "GEMINI": ("google", "gemini/", "generativelanguage.googleapis.com"),
}


def read_env(path):
    # Match the unquoted KEY=value format consumed by podman --env-file.
    values = {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if separator:
            values[key.strip()] = value.strip()
    return values


def numbered_models(values):
    for provider, (alias, prefix, host) in PROVIDERS.items():
        pattern = rf"{provider}_(?:API_KEY|MODEL)_([2-9]|[1-9][0-9]+)"
        numbers = sorted({int(match[1]) for key, value in values.items()
                          if value and (match := re.fullmatch(pattern, key))})
        for number in numbers:
            model_var = f"{provider}_MODEL_{number}"
            key_var = f"{provider}_API_KEY_{number}"
            if not values.get(model_var):
                model_var = f"{provider}_MODEL"
            if not values.get(key_var):
                key_var = f"{provider}_API_KEY"
            if not values.get(model_var):
                raise ValueError(f"Set {provider}_MODEL_{number} or {provider}_MODEL")
            yield f"{alias}_{number}", model_var, key_var, prefix, host

def local_settings(root, values):
    """Existing .env files inherit the shipped local deployment defaults."""
    defaults = read_env(root / ".env.example")
    settings = {"GATEWAY_KEY": values.get("GATEWAY_KEY", defaults["GATEWAY_KEY"])}
    for role, prefix in LOCAL_PREFIXES.items():
        for suffix, old_suffix in (("IMAGE", "IMAGE"), ("MODEL_ID", "MODEL")):
            key = f"{prefix}_{suffix}"
            legacy = f"LOCAL_{LEGACY_ROLES[role]}_{old_suffix}"
            settings[key] = values.get(key) or values.get(legacy) or defaults[key]
    return settings


if __name__ == "__main__":
    import argparse

    root = Path(__file__).resolve().parent.parent
    env_file = root / ".env"
    settings = local_settings(root, read_env(env_file) if env_file.exists() else {})
    parser = argparse.ArgumentParser(description="Read a local deployment setting")
    parser.add_argument("role", choices=LOCAL_PREFIXES)
    print(settings[LOCAL_PREFIXES[parser.parse_args().role] + "_IMAGE"])
