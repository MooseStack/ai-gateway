---
title: Token limits
---

# Token limits

Each gateway gives the `limited` alias **100 tokens per minute**. LiteLLM and
Praxis reject an oversized prompt before generation. Bifrost counts tokens
after generation and rejects the next request.

| Behavior | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Native limit | Model `itpm` | `token_rate_limit` filter | Provider governance |
| Tokens counted | Input only | Estimated input + requested output | Actual input + output |
| First request with a fresh budget | HTTP 429 | HTTP 429 | HTTP 200 |
| Follow-up | Not needed | Not needed | HTTP 429 |

## Compare without provider keys

The demo sends “hello” 300 times in one prompt and caps output at 16 tokens.
For Bifrost, the client sends a short follow-up if the first request succeeds.

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo limits --gateway "$gateway"
done
```

Look for **PASS: HTTP 429** under each gateway. If Bifrost rejects the first
request on a repeat run, wait one minute for its budget to reset.

## Praxis build

The published Praxis AI 0.14.0 images omit the experimental
[token rate limit filter](https://github.com/praxis-proxy/ai/blob/v0.14.0/docs/filters/control/token_rate_limit.md).
On first startup, Podman builds and caches an image with the filter enabled.
You don't need Rust on the host.

If your stack predates this demo, [reload all three gateways](../03-operations.md#reload-configuration)
to pick up the new image and settings. Saved volumes are preserved.
