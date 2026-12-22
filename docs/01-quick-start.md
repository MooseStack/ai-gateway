---
title: "1. Quick start"
permalink: /quick-start.html
---

# 1. Quick start

Requires **Podman** and **Python 3.10+**. No Python packages to install.
Starting Praxis also requires `curl`, `tar`, and `sha256sum` for a one-time [native filter build](features/limits.md#praxis-build), which can take several minutes.

## 1. Start

```bash
git clone https://github.com/MooseStack/ai-gateway.git
cd ai-gateway
cp .env.example .env  # Skip if .env already exists.
bash podman-up.sh
python3 -m demo.test_models_client
```

Startup downloads missing images. The client checks chat, embeddings, and speech
transcription on each gateway. To use your own recording, add `--wav speech.wav`.

### Local inference endpoints

The demo client authenticates to each gateway with `GATEWAY_KEY` from `.env`
(default: `sk-bf-shared-gateways-key123`). No cloud credentials are needed for local models.
See [which key goes where](02-feature-comparison.md#which-api-key-goes-where).

Configure the four local images and their native model IDs in [.env.example](https://github.com/MooseStack/ai-gateway/blob/main/.env.example)
by copying the settings into your `.env`. Existing setups use the example defaults
for missing settings. After changing a deployment, run `bash podman-down.sh`
(without `--purge`) and `bash podman-up.sh` to recreate its containers.

The main script starts all four CPU models and three gateways. To start only the
models, run `bash scripts/models-up.sh`. The smoke client calls each gateway's
native API and checks the chat answer, embedding vector, and audio transcript.

For example, send a native chat request to Praxis:

```bash
curl -sS http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.5-2b","messages":[{"role":"user","content":"Say hello."}]}'
```

Use `POST /v1/embeddings` with JSON fields `model` and `input`, or
`POST /v1/audio/transcriptions` with multipart fields `model` and `file`.
LiteLLM and Praxis accept the model IDs below. Bifrost also needs a provider prefix.

| Operation | LiteLLM / Praxis | Bifrost |
| --- | --- | --- |
| Chat | `qwen3-0.6b` | `chat_1/qwen3-0.6b` |
| Chat | `qwen3.5-2b` | `chat_2/qwen3.5-2b` |
| Embeddings | `qwen3-embedding-0.6b` | `embedding/qwen3-embedding-0.6b` |
| Transcription | `nemotron-3.5-asr-streaming-0.6b` | `asr/nemotron-3.5-asr-streaming-0.6b` |

In [.env.example](../.env.example), each deployment has an `_IMAGE` and a `_MODEL_ID`.
The prefixes are `LOCAL_CHAT_1` (default), `LOCAL_CHAT_2`, `LOCAL_EMBEDDING`, and
`LOCAL_ASR`. To swap models, change the values, not the keys.
The bundled llama.cpp chat server can use up to 128 tokens for reasoning. The smoke test allows 256 tokens total so there is room for the final answer.

Older role-based keys still work when the new key is unset.

## 2. Compare local chat

Run the same prompt through LiteLLM, Praxis, and Bifrost using the local
`qwen3.5-2b` model. No provider key is needed.

```bash
python3 -m demo --model qwen3.5-2b
```

Each gateway has its own heading. Under it, you'll see the HTTP status,
latency, model ID, answer, and token usage. To run just one gateway:

```bash
python3 -m demo chat --gateway praxis --model qwen3.5-2b
```

Without `--model`, the demo defaults to `qwen3-0.6b`. Its OBeaver server
reports unknown token counts as `-1` through Praxis. A bridge removes those
counts for LiteLLM and Bifrost, so you may see zeros or `null` instead.

## 3. Try OpenAI (optional)

Set `OPENAI_API_KEY` in `.env` (`OPENAI_MODEL` defaults to
`openai/gpt-4.1-mini`), then [reload the containers](03-operations.md#reload-configuration)
and run:

```bash
python3 -m demo --model openai
```

Chat and translation now call OpenAI and incur charges. Output includes answers,
latency, model IDs, and token usage. Sequential timings are not a controlled benchmark.

## Run one gateway

```bash
bash podman-up.sh bifrost
python3 -m demo.test_models_client --gateway bifrost
```

Use `litellm` or `praxis` for the others. `praxis-ai` remains a shell alias.

| Gateway | Address | Container |
| --- | --- | --- |
| LiteLLM | <http://localhost:4000> (Admin UI at [/ui](http://localhost:4000/ui)) | `gateway-litellm` |
| Praxis AI | <http://localhost:8080> | `gateway-praxis` |
| Bifrost | <http://localhost:8081> (includes web UI) | `gateway-bifrost` |

See [LiteLLM Admin UI](03-operations.md#litellm-admin-ui) for login and database storage and
[Bifrost UI login and storage](03-operations.md#bifrost-ui-storage) for dashboard access.

## Stop

```bash
bash podman-down.sh
```

Pass a gateway name to stop only that gateway. Add `--purge` to also delete saved
database and UI data for the selected gateways:

```bash
bash podman-down.sh litellm --purge
bash podman-down.sh --purge  # Delete saved data for all gateways.
```

Normal shutdown preserves saved data. For connection errors and logs, see
[operations](03-operations.md).
