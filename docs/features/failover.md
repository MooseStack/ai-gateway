---
title: Failover
---

# Failover

Recover from an unavailable upstream. These configurations exercise different
recovery mechanisms.

| Behavior | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Recovery unit | Model alias | Endpoint in the same cluster | Provider/model in the request |
| Configuration | Router fallback list | Load balancer retry policy | Client `fallbacks` field |
| Trigger | Unreachable deployment | Connection failure on selected endpoint | Unreachable provider |
| Local destination | Qwen alias | Second chat server | `chat_2/qwen3.5-2b` |
| Cloud destination | `openai` | OpenAI endpoint | `openai/openai` |

LiteLLM and Bifrost start at the unavailable destination. Praxis balances across
both endpoints and may select the working one first. Inspect
`podman logs gateway-praxis` for a connection failure and retry; success alone
does not prove a retry.

## Compare without provider keys

[Reload](../03-operations.md#reload-configuration) LiteLLM and Praxis if they
were started before the local failover routes were added.

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo failover --gateway "$gateway" --model qwen3.5-2b
done
```

Under each heading, compare the requested alias with the recovery target.
LiteLLM reports fallback attempts in its response headers. Praxis uses the
`local-failover` cluster. Bifrost sends the fallback list in the request body.

## Compare with OpenAI (optional)

Set `OPENAI_API_KEY` and [reload](../03-operations.md). Successful calls incur OpenAI charges.

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo failover --gateway "$gateway" --model openai
done
```
