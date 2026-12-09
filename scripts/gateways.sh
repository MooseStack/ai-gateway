#!/usr/bin/env bash
# Shared backend and gateway launch definitions; sourced from the repository root.
source gateways/litellm/start.sh
source gateways/praxis-ai/start.sh
source gateways/bifrost/start.sh

start_backend() {
  start_container "$backend" \
    -v "$PWD/demo/backend.py:/app/backend.py:ro,Z" \
    docker.io/library/python:3.12-slim python /app/backend.py
}
