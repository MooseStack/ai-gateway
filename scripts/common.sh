#!/usr/bin/env bash
# Shared target selection and container lifecycle. Source from the repository root.
network=gateway-demo
backend=gateway-demo-backend

select_gateways() {
  local target=${1:-all}
  [[ $# -le 1 ]] || { echo 'Expected at most one target.' >&2; exit 1; }
  case "$target" in
    all) gateways=(litellm praxis bifrost) ;;
    praxis-ai|praxis) gateways=(praxis) ;;
    litellm|bifrost) gateways=("$target") ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 1 ;;
  esac
}

usage() {
  echo "Usage: bash $(basename -- "$0") [litellm|praxis|praxis-ai|bifrost|all]"
}

start_container() {
  local name=$1
  shift
  if podman container exists "$name"; then
    podman start "$name"
  else
    podman run -d --name "$name" --network "$network" "$@"
  fi
}

remove_container() {
  if podman container exists "$1"; then podman rm -f "$1"; fi
}
