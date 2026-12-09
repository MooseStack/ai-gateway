---
title: Multiple keys and models
---

# Multiple keys and models

Create separate aliases for credentials or models from the same provider.

- **LiteLLM:** model-list entry.
- **Praxis AI:** route, credential, and cluster.
- **Bifrost:** provider entry with a key and model alias.

Select aliases explicitly; these examples do not exercise automatic key rotation
or load balancing. See [provider routing](providers.html) for supported providers.
The client adds Bifrost's provider prefix.

## Add a deployment

Add to `.env`, then [reload](../operations.html):

```dotenv
OPENAI_API_KEY_2=your-second-key
OPENAI_MODEL_2=openai/gpt-4.1-mini
```

## Compare deployments through each gateway

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo providers --gateway "$gateway" --models openai openai_2
done
```

Each alias uses its selected key and model. Calls incur provider charges.

## Numbering rules

- Suffixes start at `_2`; gaps are allowed.
- A missing or blank numbered key/model reuses its base setting.
- At least the numbered model or base model must be set.
- Leave both numbered settings blank to omit the alias.
- `ANTHROPIC_*_2` creates `anthropic_2`; `GEMINI_*_2` creates `google_2`.

Select one directly with `python3 -m demo chat --gateway bifrost --model openai_2`.
