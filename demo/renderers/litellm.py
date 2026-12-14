"""Add numbered LiteLLM model aliases."""
import json

from ..settings import numbered_models


def render(root, values):
    models = [f"""  - model_name: {alias}
    litellm_params:
      model: os.environ/{model_var}
      api_key: os.environ/{key_var}"""
              for alias, model_var, key_var, _, _ in numbered_models(values)]
    template = (root / "gateways/litellm/config.yaml").read_text()
    for role in ("INSTRUCT", "AUDIO", "EMBEDDING"):
        key = f"LOCAL_{role}_MODEL"
        template = template.replace('"${' + key + '}"', json.dumps("openai/" + values[key]))
    return template.replace(
        "  # GENERATED_MODELS", "\n".join(models))
