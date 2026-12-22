---
title: Request translation
---

# Request translation

Send Anthropic Messages to an OpenAI-compatible backend and receive an Anthropic Messages
response. This translates the client format; [native provider routing](providers.md)
selects the backend. No Anthropic key is needed.

| Behavior | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Client endpoint | `/v1/messages` | `/v1/messages` | `/anthropic/v1/messages` |
| OpenAI upstream format | Responses | Chat Completions | Chat Completions |
| Translation setup | Built-in adapter | Explicit filter chain | Anthropic integration |

The Python client selects the endpoint.

## Compare without provider keys

Use the local Qwen model. If Praxis was started before the local Messages
route was added, reload it with `bash podman-down.sh praxis` followed by
`bash podman-up.sh praxis`.

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo translate --gateway "$gateway" --model qwen3.5-2b
done
```

Under each gateway heading, the log shows the client’s POST URL and JSON body, including your prompt, but
not authentication headers. Bifrost’s model ID includes the provider prefix.
After the answer and token usage, look for `type=message` and a `text` content
block. These confirm the Anthropic response format. The gateway’s outgoing
request to the model is not visible to the client.

## Compare with OpenAI (optional)

The `openai` alias calls OpenAI, not the local model. Set `OPENAI_API_KEY`
in `.env` and [reload all three gateways](../03-operations.md#reload-configuration).
These calls incur charges. An empty key can cause HTTP 401 on LiteLLM and
Praxis or `no_key_supports_model` on Bifrost.

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo translate --gateway "$gateway" --model openai
done
```

Expect an Anthropic Messages response containing the model’s answer.
