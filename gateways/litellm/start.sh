#!/usr/bin/env bash
litellm_image=ghcr.io/berriai/litellm:v1.113.0

litellm_db_image=registry.access.redhat.com/hi/postgresql:19

show_litellm_access() {
  printf 'LiteLLM\n  Web UI:   http://localhost:4000/ui\n  Username: demo\n  Password: demo\n'
}

start_litellm_db() {
  start_container gateway-litellm-db \
    -e POSTGRES_USER=demo \
    -e POSTGRES_PASSWORD=demo \
    -e POSTGRES_DB=litellm \
    -v gateway-litellm-db-data:/var/lib/postgresql:Z \
    "$litellm_db_image"
  local attempt
  for attempt in {1..60}; do
    if podman exec gateway-litellm-db pg_isready -h 127.0.0.1 -U demo -d litellm; then
      if ! podman exec -e PGPASSWORD=demo gateway-litellm-db \
        psql -h gateway-litellm-db -U demo -d litellm -v ON_ERROR_STOP=1 -Atqc 'SELECT 1'; then
        echo 'PostgreSQL is running, but the demo database login failed.' >&2
        echo 'Existing database volumes retain their original roles and passwords.' >&2
        echo 'To discard saved LiteLLM data, run: bash podman-down.sh litellm --purge' >&2
        echo 'See docs/03-operations.md, LiteLLM Admin UI, for the data-preserving login migration.' >&2
        return 1
      fi
      return 0
    fi
    sleep 1
  done
  echo 'PostgreSQL did not become ready; check podman logs gateway-litellm-db.' >&2
  return 1
}

start_litellm() {
  start_litellm_db
  start_container gateway-litellm -p 127.0.0.1:4000:4000 --env-file .env -e GATEWAY_KEY \
    -e UI_USERNAME=demo -e UI_PASSWORD=demo \
    -e DATABASE_URL=postgresql://demo:demo@gateway-litellm-db:5432/litellm \
    -v "$PWD/.generated/litellm.yaml:/app/config.yaml:ro,Z" \
    "$litellm_image" --config /app/config.yaml --port 4000 --num_workers 1
}
