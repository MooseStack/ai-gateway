# LiteLLM vs Praxis AI vs Bifrost

GitHub Pages: [moosestack.github.io/ai-gateway/](https://moosestack.github.io/ai-gateway/)

Showcasing the features of different AI Gateways that proxy to different types of models.

## Prerequisites:
- `podman` /  you can use `docker` (find/replace `podman` with `docker` in scripts)
- `python`
- `curl`, `tar`, and `sha256sum` for the one-time [native filter build](docs/features/limits.md#praxis-build). (Used by Praxis to enable the rate limit feature)


## Ports and endpoints

Podman publishes these ports on `127.0.0.1` only. **On the machine running the demo,
no manual port forwarding is needed.**

| Gateway | Native API base | Web UI |
| --- | --- | --- |
| LiteLLM | `http://127.0.0.1:4000/v1` | <http://127.0.0.1:4000/ui> |
| Praxis AI | `http://127.0.0.1:8080/v1` | Not Available |
| Bifrost | `http://127.0.0.1:8081/v1` | <http://127.0.0.1:8081/> |

Use `POST /v1/chat/completions`, `POST /v1/embeddings`, or `POST /v1/audio/transcriptions`.

| Model | Direct endpoint (POST, bypasses the gateways) |
| --- | --- |
| Qwen3-0.6B | `http://127.0.0.1:8182/v1/chat/completions` |
| Qwen3.5-2B | `http://127.0.0.1:8184/v1/chat/completions` |
| Qwen3-Embedding-0.6B | `http://127.0.0.1:8181/v1/embeddings` |
| Nemotron 3.5 ASR | `http://127.0.0.1:8183/v1/audio/transcriptions` |


## Guides

1. [Quick start](docs/01-quick-start.md)
2. [Feature comparison](docs/02-feature-comparison.md)
3. [Operations](docs/03-operations.md)
4. [Development](docs/04-development.md)
