# Log Output

## Overview

The Writer and Reader share a Pod-local log. The Reader fetches the counter from Ping Pong over HTTP.

[1.1](#exercise-11--getting-started) · [1.3](#exercise-13--declarative-approach) · [1.7](#exercise-17--external-access-with-ingress) · [1.9](#exercise-19--shared-ingress) · [1.10](#exercise-110--even-more-services) · [1.11](#exercise-111--persisting-data) · [2.1](#exercise-21--connecting-pods) · [2.3](#exercise-23--keep-them-separated) · [2.5](#exercise-25--documentation-and-configmaps)

For the current setup, see [exercise 2.5](#exercise-25--documentation-and-configmaps). To reproduce an earlier exercise, check out its Git tag before running its commands.

## Exercise 1.1 — Getting Started

A lightweight Python application that generates a random UUID at startup, stores it in memory, and prints it with a UTC timestamp every five seconds.

### Requirements

- Docker Engine
- k3d
- kubectl
- A running Kubernetes cluster

Python is optional on the host because the application includes its own Python runtime through Docker.

### Project Structure

```
log_output/
├── .dockerignore
├── Dockerfile
├── main.py
├── README.md
└── manifests/
    └── deployment.yaml
```

### Running Locally

Execute the following commands from the `log_output` directory.

#### Python

```bash
python3 main.py
```

#### Docker

Build the container image:

```bash
docker build -t log-output:1.1 .
```

Run the container:

```bash
docker run --rm --name log-output-test log-output:1.1
```

### Kubernetes Deployment

Create a local cluster if one does not already exist:

```bash
k3d cluster create k3s-default \
    --servers 1 \
    --agents 2 \
    --api-port 127.0.0.1:6443
```

Import the local Docker image into the cluster:

```bash
k3d image import log-output:1.1 -c k3s-default
```

Apply the deployment manifest:

```bash
kubectl apply -f manifests/deployment.yaml
```

Verify the deployment:

```bash
kubectl get deployments
kubectl get replicasets
kubectl get pods -o wide
kubectl rollout status deployment/log-output
```

Inspect the application logs:

```bash
kubectl logs deployment/log-output --tail=5
```

### Execution Evidence

The following output was obtained from the running Kubernetes deployment:

```text
2026-12-15T00:27:35.136Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:40.136Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:45.136Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:50.137Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:55.137Z: e9f2930a-ea06-4e50-8a39-e48f63417892
```

The UUID remains unchanged throughout the application execution, while the timestamp is updated every five seconds.

### Cleanup

Remove the application deployment:

```bash
kubectl delete -f manifests/deployment.yaml
```

### Concepts Practiced

- Container image creation
- Local container images
- Kubernetes Deployments
- ReplicaSets and Pods
- Declarative YAML manifests
- Application logs
- Kubernetes rollout verification
- Local Kubernetes clusters with k3d

## Exercise 1.3 — Declarative Approach

### Objectives

- Manage Kubernetes deployments using declarative YAML manifests.
- Verify application behavior after a deployment restart.
- Understand horizontal scaling and state reconciliation.
- Validate Kubernetes self-healing capabilities.

### Declarative Configuration

The application is managed through `manifests/deployment.yaml`.

Apply the desired configuration:

```bash
kubectl apply -f manifests/deployment.yaml
```

Compare the local manifest with the current cluster configuration:

```bash
kubectl diff -f manifests/deployment.yaml
```

Applying the same configuration repeatedly does not introduce unnecessary changes.

### Deployment Restart

Restart the deployment without deleting the resource:

```bash
kubectl rollout restart deployment/log-output
kubectl rollout status deployment/log-output
```

Follow application logs:

```bash
kubectl logs -f deployment/log-output --tail=5
```

Each new application instance generates a unique UUID, which remains constant throughout its execution. A timestamp is printed every five seconds.

### Horizontal Scaling

The number of replicas was temporarily increased from 1 to 4 by modifying the deployment manifest:

```yaml
spec:
  replicas: 4
```

Apply the updated configuration:

```bash
kubectl apply -f manifests/deployment.yaml
```

Inspect the replicas:

```bash
kubectl get pods -l app=log-output -o wide
```

Inspect logs from all replicas:

```bash
kubectl logs -l app=log-output --tail=3 --prefix=true
```

Each replica generates its own independent UUID.

### Self-Healing Validation

One of the four running pods was manually deleted to simulate a pod failure.

Kubernetes automatically created a replacement pod without requiring another deployment or image build.

Observed results:

- Desired replicas: 4.
- Available replicas after recovery: 4.
- Deleted pod: Replaced automatically.
- Replacement pod: New UUID and IP address.
- Remaining pods: Unaffected.

After validation, the deployment was restored to one replica through the YAML manifest.

### Validation Results

| Test | Result |
|---|---|
| Declarative deployment | Passed |
| Configuration idempotency | Passed |
| Deployment restart | Passed |
| Continuous log monitoring | Passed |
| Horizontal scaling from 1 to 4 | Passed |
| Automatic pod replacement | Passed |
| Scaling from 4 to 1 | Passed |
| Final deployment availability | 1/1 |

### Key Learning Outcomes

- Imperative versus declarative configuration.
- Desired state and actual state.
- Kubernetes reconciliation loops.
- Deployment and ReplicaSet relationships.
- Horizontal scaling.
- Pod lifecycle management.
- Self-healing and automatic recovery.
- Version-controlled Kubernetes manifests.

### Final State

The deployment remains configured with one replica using the original `log-output:1.1` container image.

No application source code changes or container image rebuilds were required.

Exercise 1.3 — Completed.

## Exercise 1.7 — External access with Ingress

The [Python server](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.7/log_output/main.py) creates a UUID once per process. A background
thread prints it every five seconds. Each GET / computes a fresh UTC
timestamp and returns it with that same UUID as plain text. The response
sets Cache-Control to no-store. Restarting the process generates a new UUID.

### Reproduce the deployment

Run from the repository root with the [dwk cluster](../docs/architecture/kubernetes-networking.md)
running and Traefik installed. The [Deployment](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.7/log_output/manifests/deployment.yaml)
uses one replica. The [ClusterIP Service](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.7/log_output/manifests/service.yaml) exposes
port 80 and targets the named HTTP port on 8080. The
[Ingress](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.7/log_output/manifests/ingress.yaml) routes the root prefix to that Service.

```bash
docker build -t log-output:1.7 ./log_output
k3d image import log-output:1.7 -c dwk
kubectl --context k3d-dwk -n default apply -f log_output/manifests/
kubectl --context k3d-dwk -n default rollout status deployment/log-output --timeout=120s
kubectl --context k3d-dwk -n default get ingress,svc
curl -i --max-time 5 http://127.0.0.1:8081/
kubectl --context k3d-dwk -n default logs deployment/log-output --tail=10
```

### Browser validation

Open [Log Output](http://127.0.0.1:8081/) and refresh the page.
Compare the UUID with the periodic log entries from the same process.
The timestamps can differ because requests and log writes run independently.

![Log Output in the browser](../docs/screenshots/exercise-1.7-log-output.png)

### Observed results

| Check | Result |
|---|---|
| GET / through Traefik | HTTP 200, text/plain |
| UUID in HTTP response and periodic logs | 228cac71-5f3b-43ca-86ef-2e8d74b7d440 |
| Internal request from Todo to log-output-svc | Same UUID |
| GET /unknown, /api/status and /favicon.ico | HTTP 404 |
| Existing Todo NodePort on localhost port 8082 | HTTP 200 |

The [networking guide](../docs/architecture/kubernetes-networking.md)
explains how to trace the two different 404 responses.

## Exercise 1.9 — Shared Ingress

The [Ingress](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.9/log_output/manifests/ingress.yaml) now sends the exact path `/pingpong`
to Ping Pong. Log Output still serves `/` on port 8081. Both Services are
in the default namespace. Follow the [combined deployment instructions](../ping_pong/README.md#exercise-19--shared-ingress-with-log-output)
to install both applications and check the counter.

## Exercise 1.10 — Even more services

The [Deployment](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.10/log_output/manifests/deployment.yaml) runs one Pod with two containers.
The [Writer](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.10/log_output/writer/main.py) generates a UUID at startup and appends a UTC timestamp
and that UUID to `/data/output.log` every five seconds. The [Reader](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.10/log_output/reader/main.py)
mounts the same `emptyDir` read-only. Each GET request to `/` returns the complete
file as plain text. A missing or empty file produces HTTP 503 during startup.

### Run from the repository root

Use the existing k3d cluster `dwk` with Traefik mapped to 127.0.0.1:8081.
The shared Ingress also references the [Ping Pong Service](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.10/ping_pong/manifests/service.yaml)
from exercise 1.9.

```bash
docker build -t log-writer:1.10 log_output/writer
docker build -t log-reader:1.10 log_output/reader
k3d image import log-writer:1.10 log-reader:1.10 -c dwk
kubectl --context k3d-dwk -n default apply -f log_output/manifests/
kubectl --context k3d-dwk -n default rollout status deployment/log-output --timeout=120s
kubectl --context k3d-dwk -n default get pods -l app=log-output
kubectl --context k3d-dwk -n default logs deployment/log-output -c log-writer --tail=5
kubectl --context k3d-dwk -n default logs deployment/log-output -c log-reader --tail=5
curl -fsS http://127.0.0.1:8081/
```

Expect one Pod with two ready containers. Refresh after five seconds to see
additional lines. An individual Writer restart changes its UUID while retaining
earlier lines. A replacement Pod starts with a fresh volume.

![Log Output through Ingress](../docs/screenshots/exercise-1.10-log-output-emptydir.png)

[Storage design](../docs/architecture/kubernetes-storage.md) · [Validation and replacement results](../docs/evidence/exercise-1.10/README.md)

## Exercise 1.11 — Persisting data

The Writer appends a UTC timestamp and its startup UUID to an `emptyDir` every five seconds.
The Reader mounts that directory and the shared PVC read-only. GET / returns the latest complete
record and the persisted request count. Missing or invalid data returns HTTP 503.
The Writer has no mount for the counter.

[Deployment instructions](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.11/infrastructure/storage/README.md) · [Evidence](../docs/evidence/exercise-1.11/README.md)

### Recorded result

Both Pods mounted the same claim. After three requests, the counter file held 3 and the Reader displayed `Ping / Pongs: 3`. The 1.11 deployment used the local volume on agent-0.

![Shared counter after three requests](../docs/screenshots/exercise-1.11-shared-counter.png)

[Pod replacement results](../docs/evidence/exercise-1.11/lifecycle/ping-pong-validation.txt)

## Exercise 2.1 — Connecting pods

### Request flow

The Writer appends its startup UUID and a UTC timestamp to `/data/output.log` every five seconds. The Reader mounts the same Pod-local `emptyDir` read-only. For each `GET /`, it combines the latest complete line with a fresh HTTP request to [Ping Pong](../ping_pong/README.md#exercise-21--connecting-pods). The count can change between two Writer updates.

The [Reader](reader/main.py) queries `http://ping-pong-svc/pings`. The Service listens on port 80 and routes to port 8080 in the provider Pod. Neither Deployment mounts the old counter claim. The [Ingress](manifests/ingress.yaml) routes `/pingpong` to Ping Pong and the root path to Log Output.

### Deploy both applications

Use the dwk cluster with Traefik on port 8081. From the repository root, [build and load the lab images](../docs/evidence/exercise-2.1/README.md) before applying these manifests. Deploy the provider first so the Reader can pass its readiness probe.

```bash
K=(kubectl --context k3d-dwk -n default)
"${K[@]}" apply -f ping_pong/manifests/
"${K[@]}" rollout status deployment/ping-pong --timeout=120s
"${K[@]}" apply -f log_output/manifests/
"${K[@]}" rollout status deployment/log-output --timeout=120s
"${K[@]}" get pods,services,endpointslices -o wide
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

![Log Output showing three pongs through Ingress](../docs/screenshots/exercise-2.1-log-output-browser.png)

### What happened during replacement and failure

| Experiment | Observed result |
|---|---|
| [Replace Log Output](../docs/evidence/exercise-2.1/resilience/consumer-resilience.txt) | The Writer UUID changed. Ping Pong kept its Pod UID and count of 3. |
| [Read across nodes](../docs/evidence/exercise-2.1/networking/cross-node-http.txt) | The Reader on agent-0 reached Ping Pong on server-0. All five responses returned 200 and 3. |
| [Stop Ping Pong](../docs/evidence/exercise-2.1/resilience/provider-resilience.txt) | The Reader returned 503 and failed readiness. Traefik returned 503 with no available server. |
| Restore Ping Pong | The same Reader Pod recovered to 200. The new provider started at 0. |

![Five successful queries between nodes](../docs/screenshots/exercise-2.1-cross-node-http.png)

[Ingress transcript](../docs/evidence/exercise-2.1/kubernetes/ingress-http-validation.txt) · [All evidence](../docs/evidence/exercise-2.1/) · [Release notes](../docs/releases/2.1.md)

## Exercise 2.3 — Keep them separated

Log Output and Ping Pong now run in the [exercises namespace](../infrastructure/namespaces/exercises.yaml). Their shared Ingress routes `/` to `log-output-svc` and `/pingpong` to `ping-pong-svc`. The Reader still uses `http://ping-pong-svc/pings` because both applications moved together. The Writer and Reader share an `emptyDir` inside their Pod.

### Deploy from the repository root

These commands assume a running k3d cluster named `dwk` with Traefik on port 8081. For a fresh deployment, build the images below. The migration reused [images already present on all three nodes](../docs/evidence/exercise-2.3/kubernetes/image-availability.txt).

```bash
docker build -t log-writer:1.10 log_output/writer
docker build -t log-reader:2.1 log_output/reader
docker build -t ping-pong:2.1 ping_pong
k3d image import log-writer:1.10 log-reader:2.1 ping-pong:2.1 -c dwk
```

```bash
K=(kubectl --context k3d-dwk)
"${K[@]}" apply -f infrastructure/namespaces/exercises.yaml
"${K[@]}" -n exercises apply -f ping_pong/manifests/
"${K[@]}" -n exercises rollout status deployment/ping-pong --timeout=120s
"${K[@]}" -n exercises apply -f log_output/manifests/service.yaml -f log_output/manifests/deployment.yaml
"${K[@]}" -n exercises rollout status deployment/log-output --timeout=120s
"${K[@]}" get ingress -A
```

If upgrading from 2.1, verify the new Services internally before retiring the old Ingress. Avoid publishing duplicate routes. See the [cutover record](../docs/evidence/exercise-2.3/README.md) for the order of operations. Once the old route is absent, publish the new one.

```bash
kubectl --context k3d-dwk -n exercises apply -f log_output/manifests/ingress.yaml
kubectl --context k3d-dwk -n exercises get deployments,pods,services,ingress
curl --noproxy '*' -fsS http://127.0.0.1:8081/
```

### Observed routing change

| External request | Writer UUID prefix | Counter |
|---|---|---|
| GET / before migration | `f73a270e` | 0 |
| GET / after migration | `355289d2` | 3 |
| GET / after one GET /pingpong | `355289d2` | 4 |

Two requests returned HTTP 404 during the switch. Three consecutive reads reached the new Writer before the increment and three more confirmed the updated count. The old counter stayed at zero.

![Log Output served through the exercises Ingress](../docs/screenshots/exercise-2.3-log-output-browser.png)

The full lab check runs `bash scripts/cluster-health.sh --all` with Sentinel in `default`. It probes `log-output-svc.exercises` from Sentinel and verifies the local Ping Pong counter from the Reader.

[Ping Pong DNS checks](../ping_pong/README.md#exercise-23--keep-them-separated) · [Final inventory](../docs/evidence/exercise-2.3/kubernetes/final-organization.txt) · [All evidence](../docs/evidence/exercise-2.3/) · [Release notes](../docs/releases/2.3.md)

## Exercise 2.5 — Documentation and ConfigMaps

The [ConfigMap](manifests/configmap.yaml) and [Deployment](manifests/deployment.yaml) live in `exercises`. Only the Reader consumes the configuration.

| Key | How the Reader receives it | When it changes |
| --- | --- | --- |
| `information.txt` | The read-only directory `/etc/log-output` projects this key through `items`. | The [Reader](reader/main.py) opens the file on each GET. It sees new content after kubelet refreshes the volume. |
| `MESSAGE` | `env[].valueFrom.configMapKeyRef` supplies the process environment. | A replacement container starts with the new value. |

The Writer still appends records to the Pod's `emptyDir`. The Reader combines the configuration, latest complete record and read-only count from `http://ping-pong-svc/pings`. It returns HTTP 503 for a missing configured file or incomplete configuration. Local tests can omit both configuration variables to exercise the previous two-line interface.

### Reproduce the deployment

Run from the repository root on the dwk lab with Traefik mapped to 127.0.0.1 port 8081. The recorded upgrade reused Writer 1.10 and Ping Pong 2.1 from exercise 2.3. On a fresh lab, build and import those two images first using the [earlier image instructions](#exercise-23--keep-them-separated).

```bash
python3 -B log_output/tests/test_http_counter.py
python3 -B log_output/tests/test_process_recovery.py
docker build -t log-reader:2.5 log_output/reader
k3d image import log-reader:2.5 -c dwk
kubectl --context k3d-dwk apply -f infrastructure/namespaces/exercises.yaml
K=(kubectl --context k3d-dwk -n exercises)
"${K[@]}" apply -f ping_pong/manifests/
"${K[@]}" rollout status deployment/ping-pong --timeout=120s
"${K[@]}" apply -f log_output/manifests/configmap.yaml
"${K[@]}" apply -f log_output/manifests/
"${K[@]}" rollout status deployment/log-output --timeout=120s
"${K[@]}" exec deployment/log-output -c log-reader -- ls -la /etc/log-output
"${K[@]}" exec deployment/log-output -c log-reader -- printenv MESSAGE
curl --noproxy '*' -fsS --max-time 10 http://127.0.0.1:8081/
```

The [baseline request](../docs/evidence/exercise-2.5/configuration/refresh-preview.txt) returned the following body.

```text
file content: this text is from file
env variable: MESSAGE=hello world
2026-12-29T22:17:29.969Z: 0d8fffcf-f195-47a6-8b18-cbe4b99ec099.
Ping / Pongs: 0
```

![Log Output through Traefik with both ConfigMap values](../docs/screenshots/exercise-2.5-log-output-browser.png)

### Compare a file refresh with a Pod replacement

The [experiment](../scripts/configmap-refresh.py) checks the baseline by default. Run the second command only in the lab. It changes both keys temporarily and restarts Log Output twice, including restoration. Avoid concurrent edits.

```bash
python3 scripts/configmap-refresh.py
python3 -u scripts/configmap-refresh.py --apply
```

| Observation | Pod UID prefix | File | MESSAGE |
| --- | --- | --- | --- |
| Baseline | `4337a0d9` | this text is from file | hello world |
| First observed file update at +27.7 s | `4337a0d9` | updated file | hello world |
| Replacement | `ee8838e7` | updated file | updated environment |
| Restored | `6a9e21d5` | this text is from file | hello world |

The `..data` link changed while the Reader kept its container ID and zero restarts. The 27.7 seconds describe one polling run. After the first rollout, Ingress still returned the previous Writer UUID at +0.5 s. At +3.6 s it returned a new UUID and the updated message. Each phase has its own timer.

If interrupted, inspect the live ConfigMap. To restore the lab defaults, apply `log_output/manifests/configmap.yaml`, restart `deployment/log-output` in `exercises` and wait for rollout completion. In the full lab, `bash scripts/cluster-health.sh --all` checks both values from Sentinel in `project`.

[Refresh transcript](../docs/evidence/exercise-2.5/configuration/dynamic-refresh.txt) · [All evidence](../docs/evidence/exercise-2.5/) · [Release notes](../docs/releases/2.5.md)

Official Kubernetes references include [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) and [Configure a Pod to Use a ConfigMap](https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-configmap/).
