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
| Working destination | `rehearsal` or `openai` | Mock or OpenAI endpoint | `rehearsal/rehearsal` or `openai/openai` |

LiteLLM and Bifrost start at the unavailable destination. Praxis balances across
both endpoints and may select the working one first. Inspect
`podman logs gateway-praxis` for a connection failure and retry; success alone
does not prove a retry.

## Compare without keys

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo failover --gateway "$gateway" --model rehearsal
done
```

Expect **“Demo backend reached.”** with synthetic usage.

## Use OpenAI

Set `OPENAI_API_KEY`, [reload](../03-operations.md), then replace `rehearsal` with
`openai` above. The working destination uses the base OpenAI settings and incurs
charges. The failover command supports the mock or base OpenAI destination.
