---
title: Quick start
---

# Quick start

Requires **Podman** and **Python 3.10+**. No Python packages to install.

## 1. Start

```bash
git clone https://github.com/MooseStack/ai-gateway.git
cd ai-gateway
cp .env.example .env  # Skip if .env already exists.
bash podman-up.sh
python3 -m demo
```

Startup downloads missing images. All three gateways should return
**“Demo backend reached.”** for chat and Anthropic request translation, with
synthetic token counts and no API keys.

## 2. Compare one feature

```bash
for gateway in litellm praxis bifrost; do
  python3 -m demo failover --gateway "$gateway" --model rehearsal
done
```

See [failover](features/failover.html) for how recovery differs, or choose another
[feature](advanced.html).

## 3. Get real answers

Set `OPENAI_API_KEY` in `.env` (`OPENAI_MODEL` defaults to
`openai/gpt-4.1-mini`), then [reload the containers](operations.html#reload-configuration)
and run:

```bash
python3 -m demo --model openai
```

Chat and translation now call OpenAI and incur charges. Output includes answers,
latency, model IDs, and token usage. Sequential timings are not a controlled benchmark.

## Run one gateway

```bash
bash podman-up.sh bifrost
python3 -m demo --gateway bifrost
```

Use `litellm` or `praxis` for the others. `praxis-ai` remains a shell alias.

| Gateway | Address | Container |
| --- | --- | --- |
| LiteLLM | <http://localhost:4000> (Admin UI at [/ui](http://localhost:4000/ui)) | `gateway-litellm` |
| Praxis AI | <http://localhost:8080> | `gateway-praxis` |
| Bifrost | <http://localhost:8081> (includes web UI) | `gateway-bifrost` |

See [LiteLLM Admin UI](operations.html#litellm-admin-ui) for login and database storage and
[Bifrost UI login and storage](operations.html#bifrost-ui-storage) for dashboard access.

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
[operations](operations.html).
