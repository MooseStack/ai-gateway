---
title: Chat and token usage
---

# Chat and token usage

Send the same OpenAI-style request to `/v1/chat/completions` on each gateway.
Output includes the answer, latency, model ID, and token usage.

| Behavior | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Live model selection | `openai` alias | `openai` route | `openai/openai` provider + alias |
| Local model | `qwen3-0.6b` | `qwen3-0.6b` | `chat_1/qwen3-0.6b` |
| Local model | `qwen3.5-2b` | `qwen3.5-2b` | `chat_2/qwen3.5-2b` |

The Python client supplies Bifrost's provider prefix.

## Compare without provider keys

Use the local `qwen3.5-2b` model to see prompt, completion, and total token
counts under each gateway's heading:

```bash
python3 -m demo --model qwen3.5-2b
```

Each heading separates the outgoing POST URL and JSON body from the previous
gateway’s result. The response includes HTTP status, latency, model, answer,
and usage. Authentication headers are not printed.

To run the chat command separately for each gateway:

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo chat --gateway "$gateway" --model qwen3.5-2b
done
```

Without `--model`, the demo defaults to `qwen3-0.6b`. Its OBeaver server
reports unknown counts as `-1`, which Praxis passes through. A bridge removes
those counts for LiteLLM and Bifrost. Zeros from LiteLLM and `null` from
Bifrost mean usage is unavailable, not that the request used no tokens.

For Anthropic Messages instead of Chat Completions, see
[request translation without provider keys](translation.md#compare-without-provider-keys).

## Use OpenAI (optional)

Set `OPENAI_API_KEY`, [reload](../03-operations.md), then use `--model openai`
in the loop above. Add `--prompt "Your question"` to change the input.
Live calls incur charges.
