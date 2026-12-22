# Running the dwk lab

These Bash scripts target Debian on WSL2 with Docker Engine, k3d, kubectl and curl.
They expect the existing dwk cluster, one server, two agents, a k3d proxy,
and the log-output and todo-app Deployments in the default namespace.
The API address is https://127.0.0.1:6444. Run the examples from the repository root.

| Command | Effect |
|---|---|
| `bash scripts/cluster-start.sh` | Starts a stopped dwk cluster, selects k3d-dwk as the current context, waits for three named nodes and both rollouts, then runs health checks. |
| `bash scripts/cluster-health.sh` | Reads the lab state using the explicit k3d-dwk context without changing the current context. |
| `bash scripts/cluster-health.sh --todo` | Adds a GET to http://127.0.0.1:8082/ for the exercise 1.6 NodePort. |
| `bash scripts/cluster-health.sh --log-output` | Adds a GET to http://127.0.0.1:8081/ after exercise 1.7 configures the root path. |
| `bash scripts/cluster-stop.sh` | Stops dwk and checks the four containers. Keeps k3s-default, Docker and WSL untouched. |

## Interpreting the checks

The health command checks the four Docker container states, API readiness,
node readiness and the Available condition on each course Deployment.
Pod listings and restart counts are diagnostic output. An old restart count
alone does not fail the check. HTTP probes require status 200 and do not
validate the response body. Update the optional URLs as later exercises
change routing.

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
