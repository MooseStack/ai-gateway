#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source scripts/common.sh
source scripts/gateways.sh
select_gateways "$@"

[[ -f .env ]] || { echo 'First: cp .env.example .env (keys are optional).' >&2; exit 1; }
startup_log=$(mktemp)
exec 3>&2
trap 'rm -f -- "$startup_log"' EXIT
trap 'status=$?; printf "\nStartup failed. Details:\n" >&3; cat "$startup_log" >&3; exit "$status"' ERR

run_step() {
  local label=$1
  shift
  printf '  %s...\n' "$label"
  "$@" >"$startup_log" 2>&1
}

printf 'Starting gateway demo\n\n'
run_step 'Generating configuration' python3 -m demo.config
# Use the same fallback as the client for older .env files. Pass by name, not argv.
GATEWAY_KEY=$(python3 -c 'from demo.gateway import LOCAL_SETTINGS; print(LOCAL_SETTINGS["GATEWAY_KEY"])')
export GATEWAY_KEY
for gateway in "${gateways[@]}"; do
  if [[ "$gateway" == praxis ]]; then run_step 'Validating Praxis' validate_praxis; fi
done
run_step "Starting local models" bash scripts/models-up.sh
for gateway in "${gateways[@]}"; do
  run_step "Starting $gateway" "start_$gateway"
  run_step "Waiting for $gateway" python3 -m demo ready --gateway "$gateway"
done

printf '\nGateways ready\n'
for gateway in "${gateways[@]}"; do
  printf '\n'
  "show_${gateway}_access"
done
