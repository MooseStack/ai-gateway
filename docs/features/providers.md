---
title: Provider routing
---

# Provider routing

Use one OpenAI-style client with different providers.

## Compare local deployments without provider keys

```bash
for gateway in litellm praxis bifrost; do
  GATEWAY_KEY=sk-bf-shared-gateways-key123 python3 -m demo providers --gateway "$gateway" --models qwen3.5-2b
done
```

The `providers` command shows the **full gateway authentication header** between
the POST URL and the JSON body. Use a demo key and redact the header before
sharing terminal output. Provider credentials are not shown.

```text
OpenAI Chat Completions request: POST http://127.0.0.1:4000/v1/chat/completions
Authorization: Bearer sk-bf-shared-gateways-key123
```

Praxis shows HTTP Basic credentials (Base64 of `demo:<gateway key>`).
Bifrost shows `x-bf-vk`. Neither local model requires a provider key.
Replace the inline `GATEWAY_KEY` with `invalid-key` to see HTTP 401.
Each gateway stops at the first failed request.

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
