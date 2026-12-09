"""Add numbered LiteLLM model aliases."""
from ..settings import numbered_models


def render(root, values):
    models = [f"""  - model_name: {alias}
    litellm_params:
      model: os.environ/{model_var}
      api_key: os.environ/{key_var}"""
              for alias, model_var, key_var, _, _ in numbered_models(values)]
    return (root / "gateways/litellm/config.yaml").read_text().replace(
        "  # GENERATED_MODELS", "\n".join(models))
