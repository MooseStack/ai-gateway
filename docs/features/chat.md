---
title: Chat and token usage
---

# Chat and token usage

Send the same OpenAI-style request to `/v1/chat/completions` on each gateway.
Output includes the answer, latency, model ID, and token usage.

| Behavior | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Live model selection | `openai` alias | `openai` route | `openai/openai` provider + alias |
| Local model | `instruct` | `instruct` | `instruct/instruct` |

The Python client supplies Bifrost's provider prefix.

## Compare without keys

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo chat --gateway "$gateway" --model instruct
done
```

Each gateway returns a locally generated answer. Usage may be absent if the model does not report token counts.

## Use OpenAI

Set `OPENAI_API_KEY`, [reload](../03-operations.md), then use `--model openai`
in the loop above. Add `--prompt "Your question"` to change the input.
Live calls incur charges.
