"""Generate gateway configs without copying credentials."""
import argparse
from pathlib import Path

from .renderers import bifrost, litellm, praxis
from .settings import local_settings, read_env


RENDERERS = {"bifrost.json": bifrost.render, "litellm.yaml": litellm.render,
             "praxis.yaml": praxis.render}


def render_configs(root, values):
    values = {**values, **local_settings(root, values)}
    key = values["GATEWAY_KEY"]
    if not key.startswith("sk-bf-") or len(key) == 6 or not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError("GATEWAY_KEY must start with sk-bf- and have a nonempty printable ASCII suffix without spaces")
    return {name: render(root, values) for name, render in RENDERERS.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--output-dir", type=Path, default=Path(".generated"))
    args = parser.parse_args()
    try:
        configs = render_configs(Path(__file__).resolve().parent.parent, read_env(args.env_file))
    except ValueError as error:
        parser.error(str(error))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in configs.items():
        (args.output_dir / name).write_text(content)


if __name__ == "__main__":
    main()
