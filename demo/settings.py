"""Read provider settings as data; resolve numbered deployment aliases."""
from pathlib import Path
import re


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
    return {key: values.get(key) or default
            for key, default in read_env(root / ".env.example").items()
            if key.startswith("LOCAL_")}


if __name__ == "__main__":
    import argparse

    root = Path(__file__).resolve().parent.parent
    env_file = root / ".env"
    settings = local_settings(root, read_env(env_file) if env_file.exists() else {})
    parser = argparse.ArgumentParser(description="Read a local deployment setting")
    parser.add_argument("key", choices=settings)
    print(settings[parser.parse_args().key])
