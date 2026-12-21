#!/usr/bin/env bash
praxis_image=ghcr.io/praxis-proxy/ai:0.14.0

show_praxis_access() {
  printf 'Praxis\n  API:      http://localhost:%s\n  Web UI:   Not configured\n' "${PRAXIS_PORT:-8080}"
}

validate_praxis() {
  podman run --rm --env-file .env \
    -v "$PWD/.generated/praxis.yaml:/etc/praxis/demo.yaml:ro,Z" \
    "$praxis_image" --validate -c /etc/praxis/demo.yaml
}

start_praxis() {
  local port=${PRAXIS_PORT:-8080} name=gateway-praxis
  if [[ "$port" != 8080 ]]; then name=gateway-praxis-alt; fi
  start_container "$name" -p "127.0.0.1:$port:8080" --env-file .env \
    -v "$PWD/.generated/praxis.yaml:/etc/praxis/demo.yaml:ro,Z" \
    "$praxis_image" -c /etc/praxis/demo.yaml
}
