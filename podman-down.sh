#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source scripts/common.sh

usage() {
  echo "Usage: bash $(basename -- "$0") [litellm|praxis|praxis-ai|bifrost|all] [--purge]"
  echo '  --purge  Delete saved database and UI data for the selected gateways.'
}

purge=false
targets=()
for arg in "$@"; do
  case "$arg" in
    --purge) purge=true ;;
    *) targets+=("$arg") ;;
  esac
done
select_gateways "${targets[@]}"

shutdown_log=$(mktemp)
exec 3>&2
trap 'rm -f -- "$shutdown_log"' EXIT
trap 'status=$?; printf "\nShutdown failed. Details:\n" >&3; cat "$shutdown_log" >&3; exit "$status"' ERR

run_step() {
  local label=$1
  shift
  printf '  %s...\n' "$label"
  "$@" >"$shutdown_log" 2>&1
}

remove_volume() {
  if podman volume exists "$1"; then podman volume rm "$1"; fi
}

printf 'Stopping gateway demo\n\n'
for gateway in "${gateways[@]}"; do
  # Clean up the retired demo adapter on older installations.
  if podman container exists "gateway-keyed-$gateway"; then
    run_step "Removing legacy adapter" podman rm -f "gateway-keyed-$gateway"
  fi
  run_step "Stopping $gateway" remove_container "gateway-$gateway"
  if [[ "$gateway" == praxis ]]; then
    run_step "Stopping alternate Praxis" remove_container gateway-praxis-alt
  fi
  if [[ "$gateway" == litellm ]]; then
    run_step 'Stopping LiteLLM database' remove_container gateway-litellm-db
  fi
  if [[ "$purge" == true ]]; then
    case "$gateway" in
      litellm) run_step 'Deleting LiteLLM database data' remove_volume gateway-litellm-db-data ;;
      bifrost) run_step 'Deleting Bifrost UI data' remove_volume gateway-bifrost-data ;;
    esac
  fi
done
# Keep shared resources while any gateway remains.
for gateway in litellm praxis praxis-alt bifrost; do
  if podman container exists "gateway-$gateway"; then
    printf '\nSelected gateways stopped. Shared resources kept for running gateways.\n'
    exit 0
  fi
done
run_step "Stopping chat-1 compatibility service" remove_container gateway-chat-1-api
for model in embedding chat-1 chat-2 asr; do
  run_step "Stopping $model" remove_container "gateway-model-$model"
done
# Remove containers from installations predating numbered chat slots.
for legacy in gateway-instruct-api gateway-model-instruct gateway-model-large gateway-model-audio; do
  if podman container exists "$legacy"; then
    run_step "Removing legacy $legacy" remove_container "$legacy"
  fi
done
if podman container exists gateway-demo-backend; then
  run_step 'Removing legacy demo backend' remove_container gateway-demo-backend
fi
if podman network exists "$network"; then
  run_step 'Removing network' podman network rm "$network"
fi
printf '\nGateway demo stopped\n'
