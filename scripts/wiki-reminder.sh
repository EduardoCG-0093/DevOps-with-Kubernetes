#!/usr/bin/env bash
# Exercise 2.9. Deploy the hourly schedule and check one manual Job.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
k=(kubectl --context k3d-dwk -n project)
src=the_project/wiki_job
image=wiki-reminder:2.9
front=the_project/manifests/deployment.yaml
job="wiki-check-$(date -u +%s)"
echo "Exercise 2.9 | $(date -u +%FT%TZ)"
"${k[@]}" rollout status deployment/todo-backend --timeout=60s
"${k[@]}" get configmap todo-settings
"${k[@]}" apply --dry-run=server -f "$src/manifests/" -f "$front"
docker build -t "$image" "$src"
k3d image import "$image" -c dwk
"${k[@]}" apply -f "$src/manifests/" -f "$front"
"${k[@]}" rollout status deployment/todo-app --timeout=120s
"${k[@]}" get cronjob wiki-reminder
"${k[@]}" create job "$job" --from=cronjob/wiki-reminder
complete=false
for ((i=0; i<55; i++)); do
    state=$("${k[@]}" get job "$job" -o jsonpath='{range .status.conditions[?(@.status=="True")]}{.type}{" "}{end}')
    if [[ " $state " == *" Complete "* ]]; then complete=true; break; fi
    if [[ " $state " == *" Failed "* ]]; then break; fi
    sleep 2
done
"${k[@]}" get job "$job"
if [[ $complete != true ]]; then
    "${k[@]}" describe job "$job"
    "${k[@]}" get pods -l "job-name=$job" -o wide
    "${k[@]}" logs "job/$job" || true
    exit 1
fi
log=$("${k[@]}" logs "job/$job")
printf '%s\n' "$log"
curl --noproxy '*' -fsS --max-time 10 \
    --resolve sentinel.localhost:8081:127.0.0.1 http://sentinel.localhost:8081/todos |
    JOB_LOG="$log" python3 -c '
import json, os, sys
records = [json.loads(line[9:]) for line in os.environ["JOB_LOG"].splitlines()
           if line.startswith("Created: ")]
todos = json.load(sys.stdin)
if len(records) != 1 or not records[0]["text"].startswith("Read https://en.wikipedia.org/wiki/"):
    raise SystemExit("FAIL: Expected one reading reminder in the Job log")
if not isinstance(todos, list) or todos.count(records[0]) != 1:
    raise SystemExit("FAIL: Created reminder missing or duplicated in GET /todos")
print("PASS: Manual Job and Ingress agree on task ID", records[0]["id"], "and text.")
'
