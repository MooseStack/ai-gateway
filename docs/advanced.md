---
title: Feature comparison
---

# Feature comparison

This comparison covers the supplied configurations of **LiteLLM v1.113.0**,
**Praxis AI 0.14.0**, and **Bifrost v2.9.0**, which run independently.
Unconfigured features do not imply a lack of product support.

| Feature | LiteLLM | Praxis AI | Bifrost |
| --- | --- | --- | --- |
| Admin UI | Included at `/ui`; PostgreSQL configured | Not configured | Included at `/`; SQLite configured |
| [Chat and usage](features/chat.html) | OpenAI Chat Completions | OpenAI Chat Completions | OpenAI Chat Completions |
| [Anthropic → OpenAI](features/translation.html) | Via Responses API | Via Chat Completions | Via Chat Completions |
| [Provider routing](features/providers.html) | OpenAI, Anthropic, Gemini | OpenAI, Gemini-compatible API | OpenAI, Anthropic, Gemini-compatible API |
| [Multiple keys/models](features/deployments.html) | Model aliases | Routes and clusters | Provider aliases |
| [Failover](features/failover.html) | Configured model fallback | Same-cluster endpoint retry | Request-level model fallback |
| [Input-token limit](features/limits.html) | 100 tokens/minute on `limited` | Not configured | Not configured |
| [Prompt benchmarks](features/benchmarks.html) | Shared Python harness | Shared Python harness | Shared Python harness |

## Choose a mode

| Mode | Keys | Use for |
| --- | --- | --- |
| `--model rehearsal` | None | Chat, translation, failover, readiness |
| `--model openai` | `OPENAI_API_KEY` | Live answers and prompt benchmarks |
| `providers --models …` | Selected provider keys | Compare configured providers or deployments |

The default `python3 -m demo` compares chat and translation across all gateways.
Other commands default to LiteLLM and the live `openai` alias; specify
`--gateway` and `--model` to change them.

See [quick start](quick-start.html) for setup and the feature links above for demos.
Mock answers and usage are synthetic; live requests incur provider charges.
