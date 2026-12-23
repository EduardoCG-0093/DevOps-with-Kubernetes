#!/usr/bin/env bash
# Read-only snapshot for the local course lab, including optional HTTP checks.
set -euo pipefail
if (( $# > 1 )) || [[ ${1:-} != "" && $1 != --todo && $1 != --log-output && $1 != --ping && $1 != --all ]]; then
    echo "Usage: $0 [--todo|--log-output|--ping|--all]" >&2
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
for app in log-output todo-app ping-pong; do
    "${k[@]}" -n default wait --timeout=0s --for=condition=Available "deployment/$app" || failed=1
done

check_todo() {
    local url=http://sentinel.localhost:8081/ result code body
    if ! result=$(curl --resolve sentinel.localhost:8081:127.0.0.1 --noproxy '*' -sS --max-time 5 -w '\n%{http_code}' "$url"); then
        echo "Sentinel transport failure at $url" >&2
        return 1
    fi
    code=${result##*$'\n'}
    body=${result%$'\n'*}
    echo "$url HTTP $code"
    [[ $code == 200 ]] || return 1
    if [[ $body != *'<title>Sentinel | Todo App</title>'* ]]; then
        echo "Unexpected page. Sentinel title missing." >&2
        return 1
    fi
    echo "Sentinel title verified."
}

check_log_output() {
    # Probe the internal Service from the Todo Pod in the same namespace.
    "${k[@]}" -n default exec -i deployment/todo-app -- python - <<'PY'
import re
from http.client import HTTPConnection, HTTPException

conn = HTTPConnection("log-output-svc", 80, timeout=5)
try:
    conn.request("GET", "/")
    response = conn.getresponse()
    print(f"http://log-output-svc/ HTTP {response.status}")
    if response.status != 200:
        raise SystemExit(1)
    if response.headers.get_content_type() != "text/plain":
        raise SystemExit("Expected plain text from Log Output.")
    pattern = (rb"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z: "
               rb"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}")
    records = 0
    writers = set()
    while True:
        line = response.readline(128)
        if not line:
            break
        if not line.endswith(b"\n") or not re.fullmatch(pattern, line[:-1], re.I):
            raise SystemExit(f"Invalid Log Output record {records + 1}.")
        records += 1
        writers.add(line.split()[1])
    if not records or response.length not in (None, 0):
        raise SystemExit("Empty or incomplete Log Output response.")
    print(f"Log Output verified: {records} records, {len(writers)} Writer UUID(s).")
except (OSError, HTTPException) as error:
    raise SystemExit(f"Internal Service request failed: {error}")
finally:
    conn.close()
PY
}

check_ping() {
    # GET /pingpong increments the counter. Only test DNS and TCP here.
    "${k[@]}" -n default exec -i deployment/log-output -c log-reader -- python - <<'PYTHON'
import socket

with socket.create_connection(("ping-pong-svc", 80), timeout=5):
    print("ping-pong-svc:80 TCP connected. No HTTP request sent.")
PYTHON
}

case ${1:-} in
    --todo) check_todo || failed=1 ;;
    --log-output) check_log_output || failed=1 ;;
    --ping) check_ping || failed=1 ;;
    --all)
        check_todo || failed=1
        check_log_output || failed=1
        check_ping || failed=1
        ;;
esac
if (( failed )); then echo "One or more checks failed." >&2; exit 1; fi
echo "Requested checks passed."
