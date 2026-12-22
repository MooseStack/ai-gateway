---
title: Provider routing
---

# Provider routing

Use one OpenAI-style client with different providers.

## Compare local deployments without provider keys

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo providers --gateway "$gateway" --models qwen3-0.6b qwen3.5-2b
done
```

Each gateway heading groups two requests. Compare the outgoing `model` fields
and the answers. This tests routing to two local servers, not cloud credentials
or automatic key rotation. Only the second server reports reliable token counts.

## Optional cloud providers

Set the selected keys in
`.env` and [reload](../03-operations.md). Live requests incur charges.

| Provider / alias | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| OpenAI / `openai` | Native adapter | Direct OpenAI route | Native OpenAI provider |
| Anthropic / `anthropic` | Native adapter | Not configured | Native Anthropic provider |
| Gemini / `google` | Native Gemini adapter | Gemini OpenAI-compatible endpoint | Custom OpenAI-compatible provider |

| Alias | Key | Model setting |
| --- | --- | --- |
| `openai` | `OPENAI_API_KEY` | `OPENAI_MODEL` |
| `anthropic` | `ANTHROPIC_API_KEY` | `ANTHROPIC_MODEL` |
| `google` | `GEMINI_API_KEY` | `GEMINI_MODEL` |

Keep the provider prefixes from `.env.example` in model settings.

## Compare OpenAI and Gemini

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo providers --gateway "$gateway" --models openai google
done
```

## Include Anthropic

```bash
for gateway in litellm bifrost; do
  python3 -m demo providers --gateway "$gateway" --models openai anthropic google
done
```

Praxis rejects this provider selection before making calls. For additional
credentials or models, see [multiple keys and models](deployments.md).
