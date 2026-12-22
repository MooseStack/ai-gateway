#!/usr/bin/env bash
bifrost_image=docker.io/maximhq/bifrost:v2.9.0

show_bifrost_access() {
  python3 - <<'PY'
import json
from pathlib import Path

config = json.loads(Path('.generated/bifrost.json').read_text())
auth = config['governance']['auth_config']
print('Bifrost')
print('  Web UI:   http://localhost:8081')
print(f"  Username: {auth['admin_username']}")
print(f"  Password: {auth['admin_password']}")
PY
}

start_bifrost() {
  start_container gateway-bifrost -p 127.0.0.1:8081:8080 --env-file .env -e GATEWAY_KEY \
    -v gateway-bifrost-data:/app/data \
    -v "$PWD/.generated/bifrost.json:/app/data/config.json:ro,Z" \
    "$bifrost_image"
}
