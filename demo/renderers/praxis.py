"""Render Praxis routes, credentials, path rewrites, and clusters."""
import json

from ..settings import DEFAULT_MODELS, PROVIDERS, numbered_models


def render(root, values):
    models, rewrites, credentials, clusters = [], [], [], []
    for alias, model_var, key_var, prefix, host in numbered_models(values):
        if host is None:  # No native Anthropic route in this demo.
            continue
        model = json.dumps(values[model_var].removeprefix(prefix))
        models.append(f"""          - model: {alias}
            upstream: {alias}
            target_model: {model}
            paths: [/v1/chat/completions, /v1/messages]""")
        credentials.append(f"""          - name: {alias}
            header: Authorization
            env_var: {key_var}
            header_prefix: {json.dumps('Bearer ')}""")
        clusters.append(f"""          - name: {alias}
            endpoints: ["{host}:443"]
            http:
              authority: {host}
            tls:
              sni: {host}
              verify: true""")
        if prefix == "gemini/":
            rewrites.append(f"""      - filter: path_rewrite
        allow_rewrite_override: true
        replace:
          pattern: "^/v1/(chat/completions|messages)$"
          replacement: "/v1beta/openai/chat/completions"
        conditions:
          - when:
              headers:
                x-demo-model: {alias}""")

    template = (root / "gateways/praxis-ai/config.yaml").read_text()
    for role in ("INSTRUCT", "EMBEDDING"):
        key = f"LOCAL_{role}_MODEL"
        template = template.replace('"${' + key + '}"', json.dumps(values[key]))
    for provider in ("OPENAI", "GEMINI"):
        model = (values.get(f"{provider}_MODEL") or DEFAULT_MODELS[provider]).removeprefix(PROVIDERS[provider][1])
        template = template.replace(f'"${{PRAXIS_{provider}_MODEL}}"', json.dumps(model))
    for marker, entries in {
        "          # GENERATED_MODELS": models,
        "      # GENERATED_REWRITES": rewrites,
        "          # GENERATED_CREDENTIALS": credentials,
        "          # GENERATED_CLUSTERS": clusters,
    }.items():
        template = template.replace(marker, "\n".join(entries))
    return template
