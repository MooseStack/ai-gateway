---
title: Token limits
---

# Token limits

Reject a prompt larger than LiteLLM's configured input-token budget.

| Behavior | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Demo configuration | `limited` alias, 100 input tokens/minute | Not configured | Not configured |
| Command result | Requires HTTP 429 | Reports limitation before calls | Reports limitation before calls |
| Mechanism | Pre-call model rate-limit check | Standard 0.14.0 image lacks `token_rate_limit` | Governance plugin disabled |

## Run

No provider key is needed. LiteLLM checks the budget before forwarding the
request. Run this example only on LiteLLM:

```bash
python3 -m demo limits --gateway litellm
```

The client sends 300 repetitions of “hello” against the 100-token budget and
prints **PASS** for the expected **HTTP 429**. The log abbreviates the prompt
without changing the request. The alias uses the base OpenAI model settings. The command
fails if the gateway accepts the request or returns a different status.
