# Ping Pong

## Overview

Ping Pong increments the counter on GET `/pingpong`. Log Output reads the count through GET `/pings` without incrementing it.

[1.9](#exercise-19--shared-ingress-with-log-output) · [1.11](#exercise-111--persisting-data) · [2.1](#exercise-21--connecting-pods) · [2.3](#exercise-23--keep-them-separated) · [2.7](#exercise-27--stateful-applications)

For the current setup, see [exercise 2.7](#exercise-27--stateful-applications). To reproduce an earlier exercise, check out its Git tag before running its commands.

## Exercise 1.9 — Shared Ingress with Log Output

A fresh Python process returns `pong 0` for its first `GET /pingpong`.
Each matching request increments a counter held in memory. A lock protects
the counter across threads. Each process has its own count, so this lab uses
one replica. Replacing the Pod starts a new sequence.

| Request | Service | Response |
|---|---|---|
| [GET /](http://127.0.0.1:8081/) | log-output-svc | UTC timestamp and process UUID |
| [GET /pingpong](http://127.0.0.1:8081/pingpong) | ping-pong-svc | pong followed by the current count |

The [shared Ingress](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.9/log_output/manifests/ingress.yaml) forwards the
original path. The [handler](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.9/ping_pong/main.py) matches it directly, including requests
with a query string. See the [Deployment](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.9/ping_pong/manifests/deployment.yaml) and
[Service](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.9/ping_pong/manifests/service.yaml).

### Reproduce from the repository root

Use the [dwk lab](../docs/architecture/kubernetes-networking.md) with Traefik,
host port 8081 mapped to port 80 and the default namespace. If upgrading
from 1.8, first apply the [Sentinel host rule](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.9/the_project/manifests/ingress.yaml)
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

## Exercise 1.11 — Persisting data

GET /pingpong returns the previous count and persists the increment in `/shared/counter.txt`.
A file lock serializes updates. Ping Pong writes a temporary file and replaces the counter
atomically. A fresh volume starts at zero. The TCP readiness probe leaves the count unchanged.

[Deployment instructions](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.11/infrastructure/storage/README.md) · [Evidence](../docs/evidence/exercise-1.11/README.md)

### Recorded result

Both Pods mounted the same claim. After three requests, the counter file held 3 and the Reader displayed `Ping / Pongs: 3`. The 1.11 deployment used the local volume on agent-0.

![Shared counter after three requests](../docs/screenshots/exercise-1.11-shared-counter.png)

[Pod replacement results](../docs/evidence/exercise-1.11/lifecycle/ping-pong-validation.txt)

## Exercise 2.1 — Connecting pods

### Counter ownership

Ping Pong keeps one counter per process. A lock protects concurrent updates. The [Deployment](manifests/deployment.yaml) uses one replica and probes `/pings` every five seconds. A fresh process starts at zero. The old PVC remains unused.

| Request | Response for a fresh process | Count afterward |
|---|---|---|
| Internal GET /pings | 0 | 0 |
| Public GET /pingpong | pong 0 | 1 |
| Internal GET /pings | 1 | 1 |

[Deploy both applications](../log_output/README.md#deploy-both-applications) and inspect the read-only endpoint from the Reader. The browser reaches the incrementing route through Ingress.

```bash
kubectl --context k3d-dwk -n default exec deployment/log-output -c log-reader -- \
    python -c 'from urllib.request import urlopen; print(urlopen("http://ping-pong-svc/pings", timeout=5).read().decode())'
```

### Verify through Ingress

Run from the repository root on the dwk cluster. Each request to `/pingpong` increments the counter once. Reading `/` leaves it unchanged.

```bash
base=http://127.0.0.1:8081
curl -fsS "$base/"
for i in 1 2 3; do
    curl -fsS "$base/pingpong" && echo
    curl -fsS "$base/"
done
```

Starting from zero, Ping Pong returned `pong 0`, `pong 1` and `pong 2`. The Reader reported 1, 2 and 3. Before replacing Log Output, the Reader returned

```text
2026-12-27T21:56:09.034Z: 41638e6e-58a1-47da-b613-409eca2bd470.
Ping / Pongs: 3
```

![Three requests and the corresponding counts](../docs/screenshots/exercise-2.1-http-validation.png)

### Recovery evidence

During the first outage test, the Reader still returned 200 immediately after the ready endpoints disappeared. The repeat test waited for the provider Pod to terminate and observed a 503. Restoring one replica changed the provider IP from `10.42.0.30` to `10.42.0.31`. The Reader retained its UID and reached the new Pod through the same Service name.

![Reader readiness and provider recovery](../docs/screenshots/exercise-2.1-provider-resilience.png)

[Read-only requests](../docs/evidence/exercise-2.1/kubernetes/pings-read-only.txt) · [First run](../docs/evidence/exercise-2.1/resilience/provider-resilience-race-condition.txt) · [Recovery](../docs/evidence/exercise-2.1/resilience/provider-resilience.txt) · [All evidence](../docs/evidence/exercise-2.1/)

## Exercise 2.3 — Keep them separated

The Ping Pong Deployment and ClusterIP Service now live in `exercises`. The [combined deployment guide](../log_output/README.md#exercise-23--keep-them-separated) covers image preparation, namespace creation and the shared Ingress.

### Verify the counter from Log Output

Run from the repository root after deploying both applications. This probe reads the counter without changing it.

```bash
kubectl --context k3d-dwk -n exercises exec deployment/log-output -c log-reader -- python -c '
from http.client import HTTPConnection
c = HTTPConnection("ping-pong-svc", 80, timeout=5)
c.request("GET", "/pings")
r = c.getresponse()
value = r.read().strip()
if r.status != 200 or not value.isdigit():
    raise SystemExit("Invalid counter response")
print(int(value))
c.close()
'
```

### What the parallel deployment showed

Both Pods used DNS server `10.43.0.10`. Their namespace search domains resolved the same short name to different Services. These addresses were assigned during this run and may change.

| Reader namespace | Short name | Resolved ClusterIP | Count after three requests to exercises |
|---|---|---|---|
| default | ping-pong-svc | 10.43.76.181 | 0 |
| exercises | ping-pong-svc | 10.43.241.195 | 3 |

![Independent counters in the two namespaces](../docs/screenshots/exercise-2.3-counter-independence.png)

After the Ingress switch, one external request returned `pong 3` and advanced the new counter to 4. The counter belongs to the running process and resets on restart. Cross-namespace HTTP succeeded during the experiment. Namespace separation alone did not block traffic.

The old Service was removed during cleanup. Use `ping-pong-svc.exercises` from other namespaces in the final layout.

[DNS results](../docs/evidence/exercise-2.3/networking/dns-resolution.txt) · [Counter test](../docs/evidence/exercise-2.3/networking/counter-independence.txt) · [All evidence](../docs/evidence/exercise-2.3/)

## Exercise 2.7 — Stateful applications

Ping Pong now keeps the counter in PostgreSQL 17 in the `exercises` namespace.
The [StatefulSet](database/postgres.yaml) runs one Pod named `ping-postgres-0`.
Its headless Service provides DNS for `ping-postgres` on port 5432.
The claim template requests 1 Gi from `local-path`. The replacement Pod reuses
`data-ping-postgres-0`. Local storage depends on the node that holds the data.

### Counter behavior

- `GET /pingpong` increments one row with an atomic SQL update and returns the previous value.
- Log Output calls `GET /pings` to read the committed count without changing it.
- Database errors return HTTP 503. The offline tests use a separate in-memory mode on loopback when `PGHOST` is absent.

### Reproduce the migration

Start from the running 2.6 lab with Ping Pong 2.1, Log Output and Traefik on port 8081.
Run from the repository root. Pause other requests to `/pingpong` until verification ends.

```bash
python3 scripts/ping-postgres.py deploy
kubectl --context k3d-dwk -n exercises get statefulset,pvc,svc
python3 scripts/ping-postgres.py verify
bash scripts/cluster-health.sh --all
```

The [helper](../scripts/ping-postgres.py) creates the Secret `ping-db-auth` once.
PostgreSQL initializes the schema and the restricted role on an empty data directory.
The readiness probe connects as `ping_app` and reads the counter before the application switches over.
Keep the Secret with the existing claim. Generating another password does not rotate an initialized database role.

### Observed results

The migration started at zero. In the saved verification run, `pong 1` advanced the count to 2.
Both Pod UIDs changed and the claim UID stayed the same. Three HTTP 503 responses
occurred during recovery after the database restart. SQL and Log Output then agreed on 2.
This single-replica setup allows a brief interruption during replacement.

![Counter and claim after both Pod replacements](../docs/screenshots/exercise-2.7-persistence.png)

[Deployment log](../docs/evidence/exercise-2.7/kubernetes/postgres-deployment.txt) · [Persistence test](../docs/evidence/exercise-2.7/kubernetes/persistence.txt) · [All evidence](../docs/evidence/exercise-2.7/)
