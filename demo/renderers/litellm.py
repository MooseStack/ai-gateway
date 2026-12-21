"""Add numbered LiteLLM model aliases."""
import json

from ..settings import LOCAL_PROVIDERS, numbered_models


def render(root, values):
    models = [f"""  - model_name: {alias}
    litellm_params:
      model: os.environ/{model_var}
      api_key: os.environ/{key_var}"""
              for alias, model_var, key_var, _, _ in numbered_models(values)]
    template = (root / "gateways/litellm/config.yaml").read_text()
    template = template.replace("${LOCAL_FALLBACK_ALIAS}", json.dumps(values["LOCAL_CHAT_2_MODEL_ID"]))
    for key in LOCAL_PROVIDERS.values():
        template = template.replace('model_name: "${' + key + '}"', 'model_name: ' + json.dumps(values[key]))
        template = template.replace('"${' + key + '}"', json.dumps("openai/" + values[key]))
    return template.replace(
        "  # GENERATED_MODELS", "\n".join(models))
