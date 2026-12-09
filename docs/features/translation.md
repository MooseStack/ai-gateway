---
title: Request translation
---

# Request translation

Send Anthropic Messages to an OpenAI backend and receive an Anthropic Messages
response. This translates the client format; [native provider routing](providers.html)
selects the backend. No Anthropic key is needed.

| Behavior | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Client endpoint | `/v1/messages` | `/v1/messages` | `/anthropic/v1/messages` |
| OpenAI upstream format | Responses | Chat Completions | Chat Completions |
| Translation setup | Built-in adapter | Explicit filter chain | Anthropic integration |

The Python client selects the endpoint.

## Compare without keys

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo translate --gateway "$gateway" --model rehearsal
done
```

Expect **“Demo backend reached.”** in a Messages response; usage is synthetic.

## Use OpenAI

Set `OPENAI_API_KEY` and [reload](../operations.html). Replace `rehearsal` with
`openai` in the loop above. Calls incur OpenAI charges.
