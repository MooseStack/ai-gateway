---
title: "4. Development"
permalink: /development.html
---

# 4. Development

The demo uses only Python's standard library and Bash.

## Code map

| Location | Responsibility |
| --- | --- |
| [demo/cli.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/cli.py) | Parse options and report errors |
| [demo/commands.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/commands.py) | Run feature demos |
| [demo/gateway.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/gateway.py) | HTTP, gateway routing, response display |
| [demo/readiness.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/readiness.py) | Wait for gateways without live provider calls |
| [demo/benchmark.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/benchmark.py) | Prompt trials, quality checks, JSONL output |
| [demo/settings.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/settings.py) | Read environment data and resolve numbered aliases |
| [demo/config.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/config.py) | Generate configuration files |
| [demo/renderers/](https://github.com/MooseStack/ai-gateway/tree/main/demo/renderers/) | One renderer per gateway |
| [demo/backend.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/backend.py) | Local mock Chat Completions and Responses endpoints |
| [scripts/common.sh](https://github.com/MooseStack/ai-gateway/blob/main/scripts/common.sh) | Targets and container lifecycle |
| [gateways/](https://github.com/MooseStack/ai-gateway/tree/main/gateways/) | Gateway templates, image versions, and launch arguments |
| [scripts/gateways.sh](https://github.com/MooseStack/ai-gateway/blob/main/scripts/gateways.sh) | Shared backend and gateway launch imports |
| [podman-up.sh](https://github.com/MooseStack/ai-gateway/blob/main/podman-up.sh), [podman-down.sh](https://github.com/MooseStack/ai-gateway/blob/main/podman-down.sh) | Start and stop orchestration |

## Check locally

```bash
python3 -m unittest discover -s demo
for script in podman-*.sh scripts/*.sh gateways/*/*.sh; do bash -n "$script"; done
python3 -m demo --help
```

Tests cover CLI defaults, routing, aliases, config generation, and benchmark
accounting without provider access. For a container smoke test, follow the
[quick start](01-quick-start.md), then run the offline failover example.

## Extend

- **Feature:** add a command in [demo/commands.py](https://github.com/MooseStack/ai-gateway/blob/main/demo/commands.py) and a page under `docs/features/`.
- **Gateway configuration:** edit its template or renderer; keep keys as environment references.
- **Navigation:** add the page to `docs/_data/navigation.yml`.
- **Version:** update the gateway’s `start.sh` under [gateways/](https://github.com/MooseStack/ai-gateway/tree/main/gateways/) and the [comparison](02-feature-comparison.md).

See [prompt benchmarks](features/benchmarks.md) for measurement scope and limitations.
