---
title: "2. Feature comparison"
permalink: /advanced.html
---

# 2. Feature comparison

This comparison covers the supplied configurations of **LiteLLM v1.113.0**,
**Praxis AI 0.14.0**, and **Bifrost v2.9.0**, which run independently.
Unconfigured features do not imply a lack of product support.

| Feature | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Admin UI | Included at `/ui`; PostgreSQL configured | Not configured | Included at `/`; SQLite configured |
| [Chat and usage](features/chat.md) | OpenAI Chat Completions | OpenAI Chat Completions | OpenAI Chat Completions |
| [Anthropic → OpenAI](features/translation.md) | Via Responses API | Via Chat Completions | Via Chat Completions |
| [Provider routing](features/providers.md) | OpenAI, Anthropic, Gemini | OpenAI, Gemini-compatible API | OpenAI, Anthropic, Gemini-compatible API |
| [Multiple keys/models](features/deployments.md) | Model aliases | Routes and clusters | Provider aliases |
| [Failover](features/failover.md) | Configured model fallback | Same-cluster endpoint retry | Request-level model fallback |
| [Token limits](features/limits.md) | 100 input tokens/min | 100 tokens/min, estimated at admission | 100 tokens/min, charged after generation |
| [Prompt benchmarks](features/benchmarks.md) | Shared Python harness | Shared Python harness | Shared Python harness |

## Choose a mode

| Mode | Keys | Use for |
| --- | --- | --- |
| `--model qwen3-0.6b` | None | Local chat |
| `--model qwen3.5-2b` | None | Chat, translation, failover and prompt benchmarks |
| `--model openai` | `OPENAI_API_KEY` | Live answers and prompt benchmarks |
| `providers --models …` | None for local models; selected keys for cloud | Compare configured providers or deployments |

Each gateway has a separate heading. Request logs include prompts but omit
authentication headers. Long content is abbreviated only in the display.
The logs show client requests, not the gateway’s internal network traffic.

The default `python3 -m demo` compares local chat across all gateways.
Other commands default to LiteLLM. Chat uses `qwen3-0.6b`; translation and benchmarks use `openai`. Specify
`--gateway` and `--model` to change them.

See [quick start](01-quick-start.md) for setup and the feature links above for demos.
Cloud provider requests may incur charges.
