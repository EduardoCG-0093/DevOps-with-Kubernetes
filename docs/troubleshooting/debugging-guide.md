# Kubernetes debugging guide

**DevOps with Kubernetes · Chapter 2 · Debian on WSL2 · Docker Engine · k3d / K3s**

Start with the symptom. Find the first layer that cannot do its job, then choose the smallest intervention you can verify. The commands below assume the lab context `k3d-k3s-default` and the `default` namespace.

## First minute

Run from the repository root. Check the context before continuing.

```bash
kubectl config current-context
kubectl get nodes -o wide
kubectl -n default get deployments
kubectl -n default get pods -o wide
kubectl -n default get events --sort-by=.metadata.creationTimestamp
```

Record the time, pod name, node, readiness and restart count. Repeat the observation if the state is changing. Events expire and repeated messages can be grouped.

| Observation | Next check | Question |
|---|---|---|
| Deployment shows 0/1 | `kubectl describe deployment todo-app` | Did the controller create a replica? |
| Pod stays Pending | Pod events and Node field | Was a node assigned? Is scheduling or startup blocked? |
| ImagePullBackOff | Pod events, image tag and local node images | Can this node obtain the requested image? |
| CrashLoopBackOff | Last State, exit code and previous logs | Why did the last process exit? |
| Unknown and logs return 502 | Node status and k3d agent logs | Can the API server reach the kubelet? |
| Running but unexpected output | Exact pod, image and PORT | Am I inspecting the right instance and configuration? |

## Follow one pod

List the candidates and enter the exact name of the current pod. During a rollout, the previous pod may still be terminating.

```bash
kubectl -n default get pods -l app=todo-app -o wide
read -r -p "Pod name: " pod
kubectl -n default describe pod "$pod"
kubectl -n default logs "$pod" --tail=20 --timestamps
```

In **Events**, look for the last successful operation. The scheduler assigns a node. The kubelet coordinates image retrieval and container startup with containerd. An image already imported into k3d may be present locally.

- For a restarted container, try `kubectl -n default logs "$pod" --previous --tail=20` before deleting anything. This requires previous logs from the same pod.
- For a running Todo App, use `kubectl -n default exec "$pod" -- printenv PORT`. The lab expects `8080`.
- For live changes, use `kubectl -n default get pods -w`. Ctrl+C ends the watch.

## Worked case · Incident 001

[Full incident report](./001-k3s-agent-network-failure.md) · 16 December 2026 UTC

**Symptom.** Todo App showed 0/1 and its pod was Unknown. The 502 appeared while requesting container logs through port 10250. That request tested the path to the kubelet. It did not test the Flask endpoint on port 8080.

**Evidence.** Both Docker agent containers repeatedly restarted. They briefly registered as Ready before K3s shut down. The decisive log line was `failed to find interface with specified node ip` during network policy initialization.

```bash
k3d node list
docker ps -a --filter name=k3d
docker network inspect k3d-k3s-default --format '{{range .Containers}}{{println .Name .IPv4Address}}{{end}}'
node=k3d-k3s-default-agent-0
docker inspect "$node" --format 'State={{.State.Status}} Restarts={{.RestartCount}} Started={{.State.StartedAt}}'
docker logs --since 5m "$node" 2>&1 | tail -40
```

Repeat for `agent-1`. When the container stays up, compare `docker exec "$node" ip -4 addr show eth0` with the node's Internal IP. A changing restart counter is stronger evidence of instability than a single Ready reading.

**Interpretation.** The network controller failed to initialize. Docker addresses had changed across starts, making a temporary address mismatch plausible. The initial trigger remains unconfirmed.

**Recovery used in this lab.** Stopping and starting the cluster interrupts every workload. Capture evidence first. Use this step only when the affected lab can tolerate the interruption.

```bash
k3d cluster stop k3s-default
k3d cluster start k3s-default --timeout 120s
```

**Verification.** Agent 0 stabilized at eight restarts during the observation window. All three nodes reported Ready, both Deployments reached 1/1 and log retrieval worked again. Both application pods were on agent 1 at that point. A later rollback also ran Todo App on agent 0.

```bash
kubectl get --raw='/readyz'
kubectl get nodes
kubectl -n default get deployments
kubectl -n default get pods -o wide
kubectl -n default logs deployment/todo-app --tail=10
kubectl -n default logs deployment/log-output --tail=3
```

The readiness endpoint checks the API server. Repeat the original failing operation to confirm recovery.

## Two lessons from the exercises

**1.3 · Self-healing.** Deleting one managed pod left three of four desired replicas. The ReplicaSet created a replacement with a new name, IP and UUID. The surviving processes kept their UUIDs. A restart inside an existing pod instead increments its container restart count. A persistent code or configuration error can recur on every attempt.

**1.4 · Configuration drift.** A rollback restored `todo-app:1.2` while the manifest still specified `todo-app:1.4`. Compare the live state and the file before choosing which version to keep.

```bash
kubectl -n default rollout history deployment/todo-app
kubectl -n default diff -f the_project/manifests/deployment.yaml
```

A diff exit code of 1 means differences were found. In this exercise, reapplying the manifest restored 1.4. During an incident, confirm the newer version is safe before reapplying it.

## Adding a case

Keep the chronology in a numbered incident report. Add one reusable diagnostic step here and link to the report. Remove credentials, tokens, private keys and sensitive log values before committing.

| Field | What to record |
|---|---|
| Symptom and scope | What failed, when, and what kept working? |
| Evidence | Which command and output changed the diagnosis? |
| Cause | What is confirmed? What remains a hypothesis? |
| Action | What changed and which workloads were affected? |
| Verification | Did the original operation succeed again? For how long? |
| Next time | Which check would save the most time? |

## References

- [Kubernetes · Debug Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/)
- [Kubernetes · Self-Healing](https://kubernetes.io/docs/concepts/architecture/self-healing/)
- [Kubernetes · Deployment revisions](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#checking-rollout-history-of-a-deployment)
- [K3s issue 12639 · Similar network initialization failure](https://github.com/k3s-io/k3s/issues/12639)

## Exercise 1.9 — Identify the source of a 404

Send a request and compare its path and time with the backend logs. During
the host migration, unmatched requests returned a plain-text 404 without
a new Sentinel log entry. After the shared rule was added, Log Output logged
the 404 for `/pingpong/`. Removing the trailing slash selected Ping Pong.

```bash
curl -i http://127.0.0.1:8081/pingpong/
kubectl --context k3d-dwk -n default logs deployment/log-output --since=2m
kubectl --context k3d-dwk -n default describe ingress log-output-ingress
```

Compare the [observed routes](../evidence/exercise-1.9/networking/shared-ingress-routing.txt).
A response status alone cannot identify the backend.

## Exercise 1.12 — An expired image remains on disk

Check the browser Network panel for a fetch to `/image` and inspect
`kubectl --context k3d-dwk -n default logs deployment/todo-app --since=30m`.
The readiness probe requests only `/`. Hidden tabs defer refresh checks.
A direct request to `/image` may itself renew the file, so observe browser
traffic first. A STALE result indicates a failed refresh or retry delay.

The first passive observation timed out 120 seconds after expiry. A new
image appeared 182.681 seconds after expiry. The logs show no completed
image request in that gap until renewal. The exact cause remains unknown.
[Timeline](../evidence/exercise-1.12/cache/expiration-analysis.txt) · [Later browser fetch](../screenshots/exercise-1.12-automatic-fetch.png)

## Exercise 2.2 — Todos returned 404

The internal GET to todo-backend-svc returned 200, but the same path through Traefik returned a Werkzeug 404. A unique query parameter appeared in the frontend logs. Gunicorn had no matching entry.

```bash
trace="dwk-22-$(date +%s)"
curl --noproxy '*' --resolve sentinel.localhost:8081:127.0.0.1 -i "http://sentinel.localhost:8081/todos?trace=$trace"
for app in todo-app todo-backend; do
    kubectl --context k3d-dwk -n default logs deployment/"$app" --since=5m | grep -F "$trace"
done
```

Changing /todos from Exact to Prefix while keeping / as Prefix restored routing on Traefik 3.6.13. The second trace appeared in Gunicorn with HTTP 200 and an empty JSON array while the frontend still ran 1.13. The change also allows nested API paths. The traces establish the destination before and after the change. Router priorities were not measured directly.

[Original trace](../evidence/exercise-2.2/kubernetes/ingress-diagnosis.txt) · [Corrected trace](../evidence/exercise-2.2/kubernetes/ingress-routing-after-fix.txt)
