#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
source scripts/common.sh

if ! podman network exists "$network"; then podman network create "$network"; fi
start_model() {
  local role=$1 port=$2 image
  image=$(python3 -m demo.settings "LOCAL_${role^^}_IMAGE")
  start_container "gateway-model-$role" -p "127.0.0.1:$port:8080" "$image"
}

start_model embedding 8181
start_model instruct 8182
start_model audio 8183
# LiteLLM and Bifrost require nonnegative usage when present.
start_container gateway-instruct-api -v "$PWD/demo/chat_proxy.py:/app/chat_proxy.py:ro,Z" \
  docker.io/library/python:3.12-slim python /app/chat_proxy.py

python3 - <<'PY'
import json
import time
from urllib.request import urlopen

for name, port in (("embedding", 8181), ("instruct", 8182), ("audio", 8183)):
    deadline = time.monotonic() + 120
    while True:
        try:
            with urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=2) as response:
                if json.load(response).get("data"):
                    break
        except (ValueError, OSError):
            pass
        if time.monotonic() >= deadline:
            raise SystemExit(f"Model not ready: check podman logs gateway-model-{name}")
        time.sleep(1)
    print(f"{name}: ready on 127.0.0.1:{port}")
PY
