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
  if [[ "$gateway" == litellm ]]; then
    run_step 'Stopping LiteLLM database' remove_container gateway-litellm-db
  fi
  if [[ "$purge" == true ]]; then
    case "$gateway" in
      litellm) run_step 'Deleting LiteLLM database data' remove_volume gateway-litellm-db-data ;;
      bifrost) run_step 'Deleting Bifrost UI data' remove_volume gateway-bifrost-data ;;
    esac
  fi
  case "$gateway" in
    bifrost) rm -f -- .generated/bifrost.json ;;
    *) rm -f -- ".generated/$gateway.yaml" ;;
  esac
done
# Keep shared resources while any gateway remains.
for gateway in litellm praxis bifrost; do
  if podman container exists "gateway-$gateway"; then
    printf '\nSelected gateways stopped. Shared resources kept for running gateways.\n'
    exit 0
  fi
done
rm -rf -- .generated
run_step "Stopping instruct compatibility service" remove_container gateway-instruct-api
for model in embedding instruct audio; do
  run_step "Stopping $model" remove_container "gateway-model-$model"
done
if podman container exists gateway-demo-backend; then
  run_step 'Removing legacy demo backend' remove_container gateway-demo-backend
fi
if podman network exists "$network"; then
  run_step 'Removing network' podman network rm "$network"
fi
printf '\nGateway demo stopped\n'
