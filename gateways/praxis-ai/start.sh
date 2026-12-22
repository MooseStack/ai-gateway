#!/usr/bin/env bash
praxis_image=localhost/praxis-ai:0.14.0-token-limit

# The published images omit this opt-in filter. Use the upstream build recipe.
build_praxis() (
  local source_dir
  source_dir=$(mktemp -d)
  trap 'rm -rf -- "$source_dir"' EXIT
  cd "$source_dir"
  curl -fsSL https://codeload.github.com/praxis-proxy/ai/tar.gz/refs/tags/v0.14.0 -o ai.tar.gz
  echo '677639bbb4c18773907f9cf58086f1897a6e358f13cedebf1f52a5de198a9c69  ai.tar.gz' | sha256sum -c -
  tar -xzf ai.tar.gz
  podman build --build-arg PRAXIS_AI_FEATURES=full,token-rate-limit-filter -t "$praxis_image" ai-0.14.0
)

show_praxis_access() {
  printf 'Praxis\n  API:      http://localhost:%s\n  Web UI:   Not configured\n' "${PRAXIS_PORT:-8080}"
}

validate_praxis() {
  if ! podman image exists "$praxis_image"; then build_praxis; fi
  podman run --rm --env-file .env -e GATEWAY_KEY \
    -v "$PWD/.generated/praxis.yaml:/etc/praxis/demo.yaml:ro,Z" \
    "$praxis_image" --validate -c /etc/praxis/demo.yaml
}

start_praxis() {
  local port=${PRAXIS_PORT:-8080} name=gateway-praxis
  if [[ "$port" != 8080 ]]; then name=gateway-praxis-alt; fi
  start_container "$name" -p "127.0.0.1:$port:8080" --env-file .env -e GATEWAY_KEY \
    -v "$PWD/.generated/praxis.yaml:/etc/praxis/demo.yaml:ro,Z" \
    "$praxis_image" -c /etc/praxis/demo.yaml
}
