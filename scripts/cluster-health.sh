#!/usr/bin/env bash
# Read-only snapshot for the local course lab, including optional HTTP checks.
set -euo pipefail
if (( $# > 1 )) || [[ ${1:-} != "" && $1 != --todo && $1 != --log-output ]]; then
    echo "Usage: $0 [--todo|--log-output]" >&2
    exit 2
fi
k=(kubectl --context k3d-dwk --request-timeout=10s)
failed=0
docker info >/dev/null
echo '=== Docker containers: state and restart count ==='
for name in server-0 agent-0 agent-1 serverlb; do
    state=$(docker inspect --type container -f '{{.State.Status}} {{.RestartCount}}' "k3d-dwk-$name")
    echo "$name $state"
    if [[ $state != running\ * ]]; then failed=1; fi
done
if (( failed )); then echo "Check k3d node list before continuing." >&2; exit 1; fi
echo '=== Kubernetes API: k3d-dwk ==='
api=$("${k[@]}" config view --minify -o jsonpath='{.clusters[0].cluster.server}')
echo "$api"
if [[ $api != https://127.0.0.1:6444 ]]; then echo "Unexpected API address." >&2; exit 1; fi
"${k[@]}" get --raw=/readyz
echo
"${k[@]}" get nodes -o wide
"${k[@]}" wait --timeout=0s --for=condition=Ready \
    node/k3d-dwk-server-0 node/k3d-dwk-agent-0 node/k3d-dwk-agent-1 || failed=1
"${k[@]}" get pods -A
"${k[@]}" -n default get deployments,services,ingress
for app in log-output todo-app; do
    "${k[@]}" -n default wait --timeout=0s --for=condition=Available "deployment/$app" || failed=1
done
case ${1:-} in
    --todo) url=http://127.0.0.1:8082/ ;;
    --log-output) url=http://127.0.0.1:8081/ ;;
    *) url= ;;
esac
if [[ -n $url ]]; then
    code=$(curl --noproxy '*' -sS --max-time 5 -o /dev/null -w '%{http_code}' "$url") || failed=1
    echo "$url HTTP $code"
    if [[ $code != 200 ]]; then failed=1; fi
fi
if (( failed )); then echo "One or more checks failed." >&2; exit 1; fi
echo "Requested checks passed."
