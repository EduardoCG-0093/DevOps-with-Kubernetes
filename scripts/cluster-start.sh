#!/usr/bin/env bash
# Start the existing dwk lab. Never create or delete a cluster.
set -euo pipefail
if (( $# )); then echo "Usage: $0" >&2; exit 2; fi
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$here/cluster-namespaces.sh"
docker info >/dev/null
running=0
for name in server-0 agent-0 agent-1 serverlb; do
    state=$(docker inspect --type container -f '{{.State.Status}}' "k3d-dwk-$name")
    if [[ $state == running ]]; then ((running+=1)); fi
done
if (( running == 0 )); then
    k3d cluster start dwk --wait --timeout 180s
elif (( running == 4 )); then
    echo "dwk is already running."
else
    echo "Partial startup. Inspect the nodes before restarting." >&2
    k3d node list
    exit 1
fi
api=$(kubectl --context k3d-dwk config view --minify -o jsonpath='{.clusters[0].cluster.server}')
if [[ $api != https://127.0.0.1:6444 ]]; then echo "Unexpected API address." >&2; exit 1; fi
kubectl config use-context k3d-dwk
kubectl --context k3d-dwk wait --for=condition=Ready --timeout=120s \
    node/k3d-dwk-server-0 node/k3d-dwk-agent-0 node/k3d-dwk-agent-1
kubectl --context k3d-dwk -n "$EXERCISES_NAMESPACE" rollout status statefulset/ping-postgres --timeout=180s
kubectl --context k3d-dwk -n "$PROJECT_NAMESPACE" rollout status statefulset/todo-postgres --timeout=180s
for app in "${deployments[@]}"; do
    kubectl --context k3d-dwk -n "${app_namespace[$app]}" rollout status "deployment/$app" --timeout=120s
done
exec bash "$here/cluster-health.sh"
