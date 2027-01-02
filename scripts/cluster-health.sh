#!/usr/bin/env bash
# Read-only snapshot for the local course lab, including optional HTTP checks.
set -euo pipefail
if (( $# > 1 )) || [[ ${1:-} != "" && $1 != --todo && $1 != --log-output && $1 != --ping && $1 != --all ]]; then
    echo "Usage: $0 [--todo|--log-output|--ping|--all]" >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$here/cluster-namespaces.sh"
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
echo "Exercises: $EXERCISES_NAMESPACE | Project: $PROJECT_NAMESPACE"
"${k[@]}" -n "$EXERCISES_NAMESPACE" get deployments,services,ingress
if [[ $PROJECT_NAMESPACE != "$EXERCISES_NAMESPACE" ]]; then
    "${k[@]}" -n "$PROJECT_NAMESPACE" get deployments,services,ingress
fi
for app in "${deployments[@]}"; do
    echo "Checking ${app_namespace[$app]}/$app"
    "${k[@]}" -n "${app_namespace[$app]}" wait --timeout=0s --for=condition=Available "deployment/$app" || failed=1
done

echo '=== PostgreSQL ==='
check_ping_database() {
    local -a db=("${k[@]}" -n "$EXERCISES_NAMESPACE")
    local state claim counter
    state=$("${db[@]}" get statefulset ping-postgres \
        -o jsonpath='{.spec.replicas}{"/"}{.status.readyReplicas}') || return 1
    claim=$("${db[@]}" get pvc data-ping-postgres-0 \
        -o jsonpath='{.status.phase}{" "}{.spec.storageClassName}') || return 1
    echo "ping-postgres desired/ready $state | data-ping-postgres-0 $claim"
    [[ $state == 1/1 && $claim == "Bound local-path" ]] || return 1
    counter=$("${db[@]}" exec ping-postgres-0 -- sh -ec '
        PGPASSWORD="$APP_PASSWORD" PGCONNECT_TIMEOUT=3 psql -XAtq -h 127.0.0.1 \
            -U ping_app -d "$POSTGRES_DB" -c "SELECT value FROM public.counter WHERE id=1"
    ') || return 1
    [[ $counter =~ ^[0-9]+$ ]] || return 1
    echo "PostgreSQL read-only counter: $counter"
}
check_ping_database || { echo 'PostgreSQL check failed.' >&2; failed=1; }

check_todo_database() {
    local -a db=("${k[@]}" -n "$PROJECT_NAMESPACE")
    local state claim total
    state=$("${db[@]}" get statefulset todo-postgres \
        -o jsonpath='{.spec.replicas}{"/"}{.status.readyReplicas}') || return 1
    claim=$("${db[@]}" get pvc data-todo-postgres-0 \
        -o jsonpath='{.status.phase}{" "}{.spec.storageClassName}') || return 1
    echo "todo-postgres desired/ready $state | data-todo-postgres-0 $claim"
    [[ $state == 1/1 && $claim == "Bound local-path" ]] || return 1
    total=$("${db[@]}" exec todo-postgres-0 -- sh -ec '
        PGPASSWORD="$APP_PASSWORD" PGCONNECT_TIMEOUT=3 psql -XAtq -h 127.0.0.1 \
            -U todo_app -d "$POSTGRES_DB" -c "SELECT count(*) FROM public.todos"
    ') || return 1
    [[ $total =~ ^[0-9]+$ ]] || return 1
    echo "PostgreSQL todo count: $total"
}
check_todo_database || { echo 'Todo database check failed.' >&2; failed=1; }

echo '=== Persistent storage ==='

check_binding() {
    local pv=$1 pvc=$2 volume claim
    volume=$("${k[@]}" get pv "$pv" \
        -o jsonpath='{.status.phase}{" "}{.spec.claimRef.namespace}{"/"}{.spec.claimRef.name}') || return 1
    claim=$("${k[@]}" -n "$PROJECT_NAMESPACE" get pvc "$pvc" \
        -o jsonpath='{.status.phase}{" "}{.spec.volumeName}') || return 1

    echo "$pv -> $volume | $pvc -> $claim"
    if [[ $volume != "Bound $PROJECT_NAMESPACE/$pvc" || $claim != "Bound $pv" ]]; then
        echo "Unexpected binding for $pv and $PROJECT_NAMESPACE/$pvc." >&2
        return 1
    fi
}

check_binding sentinel-images-pv sentinel-images-pvc || failed=1

# Exercise 2.1: the historical PVC may exist but neither app should use it.
check_http_layout() {
    "${k[@]}" -n "$EXERCISES_NAMESPACE" get deployment log-output ping-pong -o json |
        python3 -c '
import json
import sys

apps = {d["metadata"]["name"]: d["spec"]["template"]["spec"]
        for d in json.load(sys.stdin)["items"]}
for name in ("log-output", "ping-pong"):
    spec = apps[name]
    for volume in spec.get("volumes", []):
        if volume.get("persistentVolumeClaim", {}).get("claimName") == "dwk-shared-pvc":
            raise SystemExit(f"{name} still uses the counter PVC.")
    for container in spec["containers"]:
        if any(e["name"] == "COUNTER_FILE" for e in container.get("env", [])):
            raise SystemExit(f"{name} still uses COUNTER_FILE.")
if not any(v["name"] == "shared-logs" and "emptyDir" in v
           for v in apps["log-output"].get("volumes", [])):
    raise SystemExit("Log Output needs shared-logs as emptyDir.")
print("HTTP layout verified. Writer and Reader retain shared-logs.")
'
}

check_http_layout || failed=1

check_todo_api() {
    # GET only. Keep task text out of the operational evidence.
    python3 - <<'API'
import json
from http.client import HTTPConnection, HTTPException

conn = HTTPConnection("127.0.0.1", 8081, timeout=5)
try:
    conn.request("GET", "/todos", headers={"Host": "sentinel.localhost:8081"})
    response = conn.getresponse()
    print(f"GET /todos via Ingress HTTP {response.status}")
    if response.status != 200 or response.headers.get_content_type() != "application/json":
        raise SystemExit("Expected HTTP 200 and JSON from Todo Backend.")
    todos = json.loads(response.read())
    if not isinstance(todos, list):
        raise SystemExit("Expected a JSON array.")
    ids = set()
    for item in todos:
        if not isinstance(item, dict):
            raise SystemExit("Expected a todo object.")
        key, text = item.get("id"), item.get("text")
        if type(key) is not int or key < 1 or key in ids:
            raise SystemExit("Invalid or duplicate todo ID.")
        if not isinstance(text, str) or not text.strip() or len(text.encode("utf-16-le")) > 280:
            raise SystemExit("Invalid todo text.")
        ids.add(key)
    print(f"Todo API verified. Valid tasks: {len(ids)}")
except (OSError, HTTPException, ValueError) as error:
    raise SystemExit(f"Todo API check failed: {error}")
finally:
    conn.close()
API
}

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
    local version
    version=$("${k[@]}" -n "$PROJECT_NAMESPACE" get deployment todo-app \
        -o jsonpath='{.spec.template.spec.containers[?(@.name=="todo-app")].env[?(@.name=="EXERCISE_VERSION")].value}') || return 1
    if [[ -z $version || $body != *"EXERCISE $version</aside>"* ||
          $body != *'data-url="/image"'* || $body != *'src="/static/js/sentinel.js"'* ]]; then
        echo "Unexpected Sentinel version or missing snapshot UI." >&2
        return 1
    fi
    if [[ $version == 1.13 || $version == 2.2 || $version == 2.4 || $version == 2.6 || $version == 2.8 || $version == 2.9 ]]; then
        if [[ $body != *'<form id="composer"'* ||
              $body != *'<input id="task" type="text" maxlength="140" required'* ||
              $body != *'type="submit" disabled>Send</button>'* ||
              $body != *'<ul id="tasks">'* ]]; then
            echo "Sentinel $version todo form or list missing." >&2
            return 1
        fi
        echo "Sentinel $version todo form, 140-character limit, Send button and list verified."
    fi
    echo "Sentinel title, exercise $version and snapshot UI verified."

    check_todo_api || return 1

    # Inspect the mounted directory without fetching /image or modifying the cache.
    "${k[@]}" -n "$PROJECT_NAMESPACE" exec -i deployment/todo-app -c todo-app -- python - <<'CACHE'
import os
from pathlib import Path
from time import time

directory = Path("/data/images")
if os.getenv("IMAGE_CACHE_DIR") != str(directory) or os.getenv("IMAGE_CACHE_TTL") != "600":
    raise SystemExit("Unexpected Sentinel cache directory or TTL.")
with open("/proc/self/mountinfo") as mounts:
    if not any(row[4] == str(directory) and "rw" in row[5].split(",")
               for row in map(str.split, mounts)):
        raise SystemExit("Missing read-write mount at /data/images.")
if not os.access(directory, os.R_OK | os.W_OK | os.X_OK):
    raise SystemExit("Insufficient access to /data/images.")
print("Sentinel cache mount verified. TTL 600 s.")
try:
    images = list(directory.glob("snapshot-*.jpg"))
    if images:
        latest = max(images, key=lambda path: path.stat().st_mtime)
        info = latest.stat()
        if not info.st_size:
            raise SystemExit("Empty Sentinel snapshot.")
        age = max(0, time() - info.st_mtime)
        state = "fresh" if age < 600 else "expired, awaiting refresh"
        print(f"{latest.name} | {info.st_size} bytes | age {int(age)} s | {state}")
    else:
        print("No snapshot yet. The cache is populated on demand.")
except FileNotFoundError:
    print("Snapshot changed during inspection. Check again if needed.")
CACHE
}

check_log_output() {
    local config
    config=$("${k[@]}" -n "$EXERCISES_NAMESPACE" get configmap log-output-config -o jsonpath='{.data}') || return 1
    # Probe the internal Service from Sentinel using the namespace-qualified Service name.
    "${k[@]}" -n "$PROJECT_NAMESPACE" exec -i deployment/todo-app -c todo-app -- python - "log-output-svc.$EXERCISES_NAMESPACE" "$config" <<'PY'
import json
import re
import sys
from http.client import HTTPConnection, HTTPException

conn = HTTPConnection(sys.argv[1], 80, timeout=5)
try:
    conn.request("GET", "/")
    response = conn.getresponse()
    print(f"http://{sys.argv[1]}/ HTTP {response.status}")
    if response.status != 200:
        raise SystemExit(1)
    if response.headers.get_content_type() != "text/plain":
        raise SystemExit("Expected plain text from Log Output.")
    pattern = (rb"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z: "
               rb"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}")
    data = json.loads(sys.argv[2])
    content = data["information.txt"].rstrip("\n")
    prefix = f"file content: {content}\nenv variable: MESSAGE={data['MESSAGE']}\n".encode()
    body = response.read(len(prefix) + 257)
    if not body.startswith(prefix):
        raise SystemExit("Reader output differs from log-output-config.")
    print("ConfigMap file and MESSAGE verified.")
    match = re.fullmatch(
        pattern + rb"\.\nPing / Pongs: ([0-9]+)\n",
        body[len(prefix):],
        re.I,
    )

    if not match or response.length not in (None, 0):
        raise SystemExit("Invalid or incomplete Log Output response.")

    print(f"Log Output verified. Ping / Pongs: {int(match[1])}")
except (OSError, HTTPException) as error:
    raise SystemExit(f"Internal Service request failed: {error}")
finally:
    conn.close()
PY
}

check_ping() {
    # Only read the counter. Never call the incrementing endpoint.
    "${k[@]}" -n "$EXERCISES_NAMESPACE" exec -i deployment/log-output -c log-reader -- python - <<'PYTHON'
import os
from http.client import HTTPConnection, HTTPException

if os.getenv("PING_PONG_URL") != "http://ping-pong-svc/pings":
    raise SystemExit("Unexpected PING_PONG_URL in Log Reader.")
conn = HTTPConnection("ping-pong-svc", 80, timeout=5)
try:
    conn.request("GET", "/pings")
    response = conn.getresponse()
    print(f"http://ping-pong-svc/pings HTTP {response.status}")
    if response.status != 200 or response.headers.get_content_type() != "text/plain":
        raise SystemExit("Expected HTTP 200 and plain text from Ping Pong.")
    raw = response.read(128)
    count = raw.removesuffix(b"\n")
    if len(raw) >= 128 or response.length not in (0, None) or not count.isdigit():
        raise SystemExit("Invalid or incomplete Ping Pong counter.")
    print(f"Ping Pong verified. Read-only counter: {int(count)}")
except (OSError, HTTPException) as error:
    raise SystemExit(f"Ping Pong request failed: {error!r}")
finally:
    conn.close()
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
