# Ping Pong

**[Exercise 2.1 — Connecting pods](../docs/evidence/exercise-2.1/)** · The HTTP counter replaces the shared counter file described in exercise 1.11.

## Exercise 1.11 — Persisting data

GET /pingpong returns the previous count and persists the increment in `/shared/counter.txt`.
A file lock serializes updates. Ping Pong writes a temporary file and replaces the counter
atomically. A fresh volume starts at zero. The TCP readiness probe leaves the count unchanged.

[Deployment instructions](../infrastructure/storage/README.md) · [Evidence](../docs/evidence/exercise-1.11/README.md)

Earlier sections describe their respective Git tags.

## Exercise 1.9 — Shared Ingress with Log Output

A fresh Python process returns `pong 0` for its first `GET /pingpong`.
Each matching request increments a counter held in memory. A lock protects
the counter across threads. Each process has its own count, so this lab uses
one replica. Replacing the Pod starts a new sequence.

| Request | Service | Response |
|---|---|---|
| [GET /](http://127.0.0.1:8081/) | log-output-svc | UTC timestamp and process UUID |
| [GET /pingpong](http://127.0.0.1:8081/pingpong) | ping-pong-svc | pong followed by the current count |

The [shared Ingress](../log_output/manifests/ingress.yaml) forwards the
original path. The [handler](main.py) matches it directly, including requests
with a query string. See the [Deployment](manifests/deployment.yaml) and
[Service](manifests/service.yaml).

### Reproduce from the repository root

Use the [dwk lab](../docs/architecture/kubernetes-networking.md) with Traefik,
host port 8081 mapped to port 80 and the default namespace. If upgrading
from 1.8, first apply the [Sentinel host rule](../the_project/manifests/ingress.yaml)
to move its catch-all route. A fresh lab only needs the two apps below.

```bash
docker build -t log-output:1.7 log_output
docker build -t ping-pong:1.9 ping_pong
k3d image import log-output:1.7 ping-pong:1.9 -c dwk
kubectl --context k3d-dwk -n default apply -f ping_pong/manifests/ -f log_output/manifests/
kubectl --context k3d-dwk -n default rollout status deployment/log-output --timeout=120s
kubectl --context k3d-dwk -n default rollout status deployment/ping-pong --timeout=120s
kubectl --context k3d-dwk -n default describe ingress log-output-ingress
curl -fsS http://127.0.0.1:8081/
curl -fsS http://127.0.0.1:8081/pingpong
echo
curl -fsS http://127.0.0.1:8081/pingpong
echo
```

Refresh the Ping Pong URL in a browser. Prior requests from inside the cluster
also count. During this run the first external response was `pong 7` after
seven internal requests.

### Evidence

![Log Output and Ping Pong on the same port](../docs/screenshots/exercise-1.9-shared-ingress.png)

[First response](../docs/screenshots/exercise-1.9-ping-pong-initial.png) · [After refreshes](../docs/screenshots/exercise-1.9-ping-pong-counter.png) · [Test results](../docs/evidence/exercise-1.9/README.md)

The [security review](../docs/security/container-security-context.md) documents an optional lab extension.
