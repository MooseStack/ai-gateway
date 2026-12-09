# LiteLLM vs Praxis AI vs Bifrost

Compare chat, request translation, provider routing, failover, and token usage
with one Python client. Requires **Podman** and **Python 3.10+**; no Python packages.

## Run the demo

```bash
cp .env.example .env  # Skip if .env already exists.
bash podman-up.sh
python3 -m demo
```

All three gateways should return **“Demo backend reached.”** for chat and
Anthropic request translation. No API keys are needed; answers and usage are
synthetic.

Stop with `bash podman-down.sh`.
Add `--purge` to also delete saved database and UI data, or target one gateway
with `bash podman-down.sh litellm --purge`.

## Documentation

- [Quick start](docs/quick-start.md): setup, live requests, and running one gateway.
- [Feature comparison](docs/advanced.md): gateway differences and feature demos.
- [Operations](docs/operations.md): configuration, troubleshooting, and Pages setup.
- [Development](docs/development.md): code map and local checks.

Browse the guides on [GitHub Pages](https://moosestack.github.io/ai-gateway/).
