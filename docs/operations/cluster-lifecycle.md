# Running the dwk lab

These Bash scripts target Debian on WSL2 with Docker Engine, k3d, kubectl and curl.
They expect the existing dwk cluster, one server, two agents, a k3d proxy,
and the log-output and todo-app Deployments in the default namespace.
The API address is https://127.0.0.1:6444. Run the examples from the repository root.

| Command | Effect |
|---|---|
| `bash scripts/cluster-start.sh` | Starts a stopped dwk cluster, selects k3d-dwk as the current context, waits for three named nodes and both rollouts, then runs health checks. |
| `bash scripts/cluster-health.sh` | Reads the lab state using the explicit k3d-dwk context without changing the current context. |
| `bash scripts/cluster-health.sh --todo` | Checks HTTP 200 and the Sentinel title at http://127.0.0.1:8081/ through Traefik. |
| `bash scripts/cluster-health.sh --log-output` | Queries http://log-output-svc/ from the Todo Pod and checks HTTP 200, plain text and timestamp/UUID format. |
| `bash scripts/cluster-stop.sh` | Stops dwk and checks the four containers. Keeps k3s-default, Docker and WSL untouched. |

## Interpreting the checks

The health command checks the four Docker container states, API readiness,
node readiness and the Available condition on each course Deployment.
Pod listings and restart counts are diagnostic output. An old restart count
alone does not fail the check. The optional probes check application identity.
The internal probe requires kubectl exec access and Python in the Todo Pod.
Recheck both paths after every routing change. See [Incident 002](../troubleshooting/002-ingress-health-checks.md).

A successful command exits with zero. A failed check or command returns a
nonzero status. If startup is partial, inspect the lab before taking action.

```bash
k3d node list
docker ps -a --filter name=k3d-dwk
docker logs --tail 40 k3d-dwk-agent-0
kubectl --context k3d-dwk get events -A --sort-by=.metadata.creationTimestamp
```

Start once per study session. Close monitoring terminals independently.
Stop once after the last exercise. The scripts never delete clusters,
rebuild images, modify manifests or edit shell aliases.

## Exercise 1.9 — Three-application health checks

From the repository root, run `bash scripts/cluster-health.sh --all`.
The check expects all three Deployments in the default namespace. It verifies
Sentinel through the host rule, Log Output internally from the Todo Pod and
Ping Pong over TCP from the Log Output Pod. The TCP check preserves the counter.

For external validation use the [two shared routes](../../ping_pong/README.md).
Each HTTP GET to Ping Pong advances the count. The Sentinel monitor connects
to loopback with the expected Host header for its default URL because Python
in this WSL environment could not resolve `sentinel.localhost`.

```bash
curl --noproxy '*' --resolve sentinel.localhost:8081:127.0.0.1 -fsS http://sentinel.localhost:8081/
```

## Exercise 1.10 — Health checks

Run `bash scripts/cluster-health.sh --all` after startup. The Log Output check
uses the Todo Pod to validate complete records from the internal Service.
Multiple Writer UUIDs are valid. The Ping Pong TCP check uses the Reader and
leaves the request counter unchanged. Check external routing separately with
`curl -fsS http://127.0.0.1:8081/`.

Run `python3 scripts/emptydir-monitor.py --output /tmp/dwk-sample --seconds 120`
with a new output directory for each run. Ctrl+C preserves partial samples and
returns 130. The monitor only observes the cluster.

## Exercise 1.12 — Sentinel health

Run `bash scripts/cluster-health.sh --todo` from the repository root.
The general check requires both PV/PVC pairs to be Bound. Complete the
Sentinel rollout first. The Todo check compares the HTML exercise label to
the Deployment, checks the image and JavaScript references, then inspects the
mount, permissions, TTL and snapshot metadata from inside the container.
A cold or expired cache is valid. The health check never calls `/image`.

Use `bash scripts/cluster-health.sh --all` to include Log Output and a TCP
check of Ping Pong. The [five HTTP samples](../evidence/exercise-1.12/operations/sentinel-version.csv)
cover the HTML page only.
