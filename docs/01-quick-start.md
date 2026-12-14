---
title: "1. Quick start"
permalink: /quick-start.html
---

# 1. Quick start

Requires **Podman** and **Python 3.10+**. No Python packages to install.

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

Configure the three local images and their native model IDs in [.env.example](https://github.com/MooseStack/ai-gateway/blob/main/.env.example)
by copying the settings into your `.env`. Existing setups use the example defaults
for missing settings. After changing a deployment, run `bash podman-down.sh`
(without `--purge`) and `bash podman-up.sh` to recreate its containers.

The main script starts all three CPU models and gateways. To start only the
models, run `bash scripts/models-up.sh`. The smoke client calls each gateway's
native API and checks the chat answer, embedding vector, and audio transcript.

For example, send a native chat request to Praxis:

```bash
curl -sS http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"instruct","messages":[{"role":"user","content":"Say hello."}]}'
```

Use `POST /v1/embeddings` with JSON fields `model` and `input`, or
`POST /v1/audio/transcriptions` with multipart fields `model` and `file`.
LiteLLM uses the aliases `instruct`, `embedding`, and `audio`; Bifrost uses
`instruct/instruct`, `embedding/embedding`, and `audio/audio`. Praxis uses the
same chat and embedding aliases as LiteLLM. For transcription it uses the
configured `LOCAL_AUDIO_MODEL` on the same port as chat and embeddings.

LiteLLM and Bifrost use a small upstream bridge
for OBeaver chat because the model reports unknown usage as negative counts;
the bridge omits that optional field rather than inventing counts.

## 2. Try the mock rehearsal

```bash
python3 -m demo
```

All three gateways should return
**“Demo backend reached.”** for chat and Anthropic request translation, with
synthetic token counts and no API keys.

### Compare failover

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo failover --gateway "$gateway" --model rehearsal
done
```

See [failover](features/failover.md) for how recovery differs, or choose another
[feature](02-feature-comparison.md).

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
