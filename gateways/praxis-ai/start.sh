#!/usr/bin/env bash
praxis_image=ghcr.io/praxis-proxy/ai:0.14.0

show_praxis_access() {
  printf 'Praxis\n  API:      http://localhost:8080\n  Web UI:   Not configured\n'
}

validate_praxis() {
  podman run --rm --env-file .env \
    -v "$PWD/.generated/praxis.yaml:/etc/praxis/demo.yaml:ro,Z" \
    "$praxis_image" --validate -c /etc/praxis/demo.yaml
}

start_praxis() {
  start_container gateway-praxis -p 127.0.0.1:8080:8080 --env-file .env \
    -v "$PWD/.generated/praxis.yaml:/etc/praxis/demo.yaml:ro,Z" \
    "$praxis_image" -c /etc/praxis/demo.yaml
}
