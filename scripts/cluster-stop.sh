#!/usr/bin/env bash
# Stop only dwk. Keep the cluster, Docker Engine and WSL available.
set -euo pipefail
if (( $# )); then echo "Usage: $0" >&2; exit 2; fi
docker info >/dev/null
lab_stopped() {
    local name state
    for name in server-0 agent-0 agent-1 serverlb; do
        state=$(docker inspect --type container -f '{{.State.Status}}' "k3d-dwk-$name") || return 2
        [[ $state == exited || $state == created ]] || return 1
    done
}
if lab_stopped; then
    echo "dwk is already stopped."
else
    result=$?
    if (( result != 1 )); then exit "$result"; fi
    k3d cluster stop dwk
    lab_stopped || { echo "Could not confirm shutdown of dwk." >&2; exit 1; }
    echo "dwk stopped."
fi
k3d cluster list
