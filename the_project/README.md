# Todo App — The Project

## Overview

A Python-based web application developed as part of the University of Helsinki's DevOps with Kubernetes course.

Sentinel serves the interface and caches a random image on a persistent volume. The Todo Backend stores tasks in a dedicated PostgreSQL database. Both applications run in the [project namespace](../docs/architecture/namespace-organization.md).

[Step 1](#exercise-12--the-project-step-1) · [Step 2](#exercise-14--the-project-step-2) · [Step 3](#exercise-15--the-project-step-3) · [Step 4](#exercise-16--the-project-step-4) · [Step 5](#exercise-18--the-project-step-5) · [Step 6](#exercise-112--the-project-step-6) · [Step 7](#exercise-113--the-project-step-7) · [Step 8](#exercise-22--the-project-step-8) · [Step 9](#exercise-24--the-project-step-9) · [Step 10](#exercise-26--the-project-step-10) · [Step 11](#exercise-28--the-project-step-11) · [Step 12](#exercise-29--the-project-step-12)

For the current setup, see [Step 12](#exercise-29--the-project-step-12). To reproduce an earlier step, check out the Git tag matching its exercise number before running its commands.

## Exercise 1.2 — The Project, Step 1

### Objectives

- Implement a basic HTTP server using Flask.
- Configure the listening port through the `PORT` environment variable.
- Containerize the application using Docker.
- Deploy the application to a Kubernetes cluster.
- Verify application execution through Kubernetes logs.

### Technology Stack

| Technology | Version |
|---|---|
| Python | 3.13 |
| Flask | 3.1.3 |
| uv | 0.13.15 |
| Docker Engine | 29.10.1 |
| Kubernetes (K3s) | 1.35.5 |
| k3d | 5.9.0 |

### Project Structure

```text
the_project/
├── .dockerignore
├── .python-version
├── Dockerfile
├── README.md
├── pyproject.toml
├── uv.lock
├── manifests/
│   └── deployment.yaml
└── src/
    └── the_project/
        └── __init__.py
```

### Local Development

Install project dependencies:

```bash
uv sync --locked
```

Start the application:

```bash
uv run the-project
```

Override the default port:

```bash
PORT=9090 uv run the-project
```

Test the HTTP endpoint:

```bash
curl http://127.0.0.1:9090
```

Expected response:

```text
Todo App
```

### Docker

Build the container image:

```bash
docker build -t todo-app:1.2 .
```

Run the container:

```bash
docker run --rm todo-app:1.2
```

Override the application port and publish it locally:

```bash
docker run --rm \
    -e PORT=9090 \
    -p 127.0.0.1:8080:9090 \
    todo-app:1.2
```

### Kubernetes Deployment

Import the local image into the k3d cluster:

```bash
k3d image import todo-app:1.2 -c k3s-default
```

Deploy the application:

```bash
kubectl apply -f manifests/deployment.yaml
```

Verify the deployment:

```bash
kubectl get deployments
kubectl get pods -o wide
kubectl rollout status deployment/todo-app
```

Inspect application logs:

```bash
kubectl logs deployment/todo-app
```

Expected output:

```text
Server started in port 8080
```

Verify the environment variable:

```bash
kubectl exec deployment/todo-app -- printenv PORT
```

### Configuration

| Variable | Default | Description |
|---|---|---|
| PORT | 8080 | HTTP server listening port. |

### Validation Results

- Local HTTP server execution: Passed.
- Environment variable configuration: Passed.
- Docker image build: Passed.
- HTTP connectivity through Docker: Passed.
- Non-root container execution: Passed.
- Kubernetes deployment: Passed.
- Rolling updates without rebuilding the image: Passed.
- Kubernetes application logs: Passed.

### Security Considerations

- The container runs as a non-root user (UID/GID 10001).
- Python dependencies are locked using `uv.lock`.
- Docker test ports are published exclusively on localhost.
- No Kubernetes Service or Ingress has been configured.
- Flask's development server is used exclusively for educational purposes and is not intended for production.

### Key Learning Outcomes

- Application containerization.
- Reproducible dependency management.
- Environment-based configuration.
- Declarative Kubernetes deployments.
- ReplicaSet and Pod lifecycle management.
- Rolling updates and deployment revisions.
- Separation of application code and runtime configuration.

### Status

Exercise 1.2 — Completed.

## Exercise 1.4 — The Project, Step 2

### Objectives

- Manage application deployments using declarative YAML manifests.
- Update container images through versioned tags.
- Perform rolling updates without deleting the Deployment.
- Understand deployment revisions and rollback procedures.
- Identify and resolve configuration drift.

### Container Image Versioning

A new container image was built using a version-specific tag
and OCI version metadata.

```bash
docker build \
    --label org.opencontainers.image.version=1.4 \
    -t todo-app:1.4 .
```

Import the image into the local Kubernetes cluster:

```bash
k3d image import todo-app:1.4 -c k3s-default
```

The application source code remained unchanged during this exercise.

### Declarative Deployment

The Kubernetes manifest is located at:

`manifests/deployment.yaml`

The container image was updated from `todo-app:1.2`
to `todo-app:1.4`.

Review the configuration changes:

```bash
kubectl diff -f manifests/deployment.yaml
```

Apply the desired configuration:

```bash
kubectl apply -f manifests/deployment.yaml
```

Verify the rolling update:

```bash
kubectl rollout status deployment/todo-app
kubectl get pods -l app=todo-app -o wide
kubectl get replicasets -l app=todo-app
```

### Deployment History

Inspect the available deployment revisions:

```bash
kubectl rollout history deployment/todo-app
```

A change-cause annotation was incorporated into the Deployment
metadata to improve change traceability.

```yaml
metadata:
  name: todo-app
  annotations:
    kubernetes.io/change-cause: "Exercise 1.4 - Deploy todo-app:1.4 using declarative configuration"
```

### Rollback Validation

A rollback was performed to simulate recovery from an
unsuccessful application update.

In this laboratory, revision 3 corresponded to todo-app:1.2.

```bash
kubectl rollout undo deployment/todo-app --to-revision=3
kubectl rollout status deployment/todo-app
```

The previous application version was successfully restored.

Revision numbers depend on the deployment history of each cluster.

### Configuration Drift

After the rollback, the running Kubernetes configuration
differed from the version-controlled manifest.

| Configuration | Container Image |
|---|---|
| Running Deployment | todo-app:1.2 |
| Local YAML manifest | todo-app:1.4 |

The discrepancy was identified using:

```bash
kubectl diff -f manifests/deployment.yaml
```

The desired configuration was restored by reapplying the manifest:

```bash
kubectl apply -f manifests/deployment.yaml
kubectl rollout status deployment/todo-app
```

### Validation Results

| Test | Result |
|---|---|
| Versioned Docker image | Passed |
| OCI version metadata | Passed |
| Declarative deployment | Passed |
| Rolling update | Passed |
| Rollback to previous version | Passed |
| Configuration drift detection | Passed |
| Declarative recovery | Passed |
| Change-cause annotation | Passed |
| Application availability | 1/1 |
| Container restarts on final pod | 0 |

### Final Application State

| Property | Value |
|---|---|
| Deployment | todo-app |
| Container image | todo-app:1.4 |
| Replicas | 1 |
| HTTP port | 8080 |
| Update strategy | RollingUpdate |
| Image pull policy | IfNotPresent |
| External access | Not configured |

Application startup was verified through Kubernetes logs:

```text
Server started in port 8080
```

### Key Learning Outcomes

- Container image versioning.
- OCI image metadata.
- Declarative configuration management.
- Rolling updates and deployment revisions.
- Rollback and application recovery.
- Configuration drift detection.
- Kubernetes annotations and change traceability.

### Related Troubleshooting

During this exercise, a Kubernetes agent networking incident
was investigated and resolved.

[Incident 001 — K3s Agent Network Initialization Failure](../docs/troubleshooting/001-k3s-agent-network-failure.md)

### Status

Exercise 1.4 — Completed.

## Exercise 1.5 — The Project, Step 3

### Objectives

- Implement an HTML response for HTTP GET requests to `/`.
- Serve static resources through Flask.
- Deploy an updated application image to Kubernetes.
- Access the application using kubectl port-forward.
- Validate HTTP connectivity from outside the cluster.

### Application Overview

Sentinel is a lightweight web interface developed as the
foundation of the Todo application.

The current implementation provides an interactive checklist
for validating Kubernetes connectivity and application access.

The checklist operates entirely in the browser and resets
when the page is refreshed. Persistent storage will be
introduced in future exercises.

### Application Preview

![Sentinel Todo App accessed through Kubernetes port forwarding](../docs/screenshots/exercise-1.5-sentinel.png)

### Application Structure

```text
src/the_project/
├── __init__.py
├── static/
│   ├── css/
│   │   └── style.css
│   └── images/
│       └── favicon.svg
└── templates/
    └── index.html
```

### HTTP Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Main application interface |
| GET | `/static/css/style.css` | Application stylesheet |
| GET | `/static/images/favicon.svg` | SVG favicon |
| GET | `/favicon.ico` | Browser favicon endpoint |

### Container Image

Build the application image from the `the_project` directory.

```bash
docker build \
    --label org.opencontainers.image.version=1.5 \
    --label org.opencontainers.image.title="Sentinel Todo App" \
    --label org.opencontainers.image.source="https://github.com/EduardoCG-0093/DevOps-with-Kubernetes" \
    -t todo-app:1.5 .
```

Import the image into the local k3d cluster.

```bash
k3d image import todo-app:1.5 -c k3s-default
```

### Kubernetes Deployment

The Deployment manifest was updated to reference `todo-app:1.5`.

Validate the manifest against the Kubernetes API server.

```bash
kubectl apply --dry-run=server -f manifests/deployment.yaml
```

Review and apply the configuration changes.

```bash
kubectl diff -f manifests/deployment.yaml

kubectl apply -f manifests/deployment.yaml

kubectl rollout status deployment/todo-app
```

Verify the deployed application.

```bash
kubectl get pods -l app=todo-app -o wide

kubectl rollout history deployment/todo-app

kubectl logs deployment/todo-app --tail=15
```

### Kubernetes Port Forwarding

A temporary TCP connection was established between the local
environment and the application running inside the Kubernetes Pod.

```bash
kubectl port-forward \
    --address 127.0.0.1 \
    deployment/todo-app \
    3003:8080
```

| Parameter | Value |
|---|---|
| Local address | 127.0.0.1 |
| Local port | 3003 |
| Container port | 8080 |
| Protocol | TCP |
| Application protocol | HTTP |

Access the application through a web browser.

[http://localhost:3003](http://localhost:3003)

The port-forward session must remain active while accessing
the application.

### HTTP Validation

Verify the application endpoint and static resources.

```bash
curl -i http://127.0.0.1:3003/

curl -I http://127.0.0.1:3003/static/css/style.css

curl -I http://127.0.0.1:3003/favicon.ico
```

Verify the local listening socket.

```bash
ss -lntp 'sport = :3003'
```

Inspect incoming HTTP requests.

```bash
kubectl logs deployment/todo-app --tail=20
```

### Connectivity and Availability Test

The port-forward session was intentionally terminated to
observe the relationship between application availability
and network accessibility.

| Verification | Active port-forward | Stopped port-forward |
|---|---|---|
| HTTP connection on localhost:3003 | 200 OK | Connection failed |
| Local port 3003 | Listening | Closed |
| Pod status | Running | Running |
| Ready containers | 1/1 | 1/1 |
| Container restarts | 0 | 0 |

The application remained running inside the cluster after
the local forwarding session was terminated.

### Validation Results

| Test | Result |
|---|---|
| Container image build | Passed |
| Image import into all three nodes | Passed |
| Declarative deployment | Passed |
| Rolling update | Passed |
| HTTP GET request | 200 OK |
| HTML rendering | Passed |
| CSS delivery | 200 OK |
| Favicon delivery | 200 OK |
| Browser connectivity | Passed |
| Local port binding | Passed |
| Configuration drift check | Passed |

### Security Considerations

- Port forwarding is restricted to the IPv4 loopback interface.
- The application container runs as a non-root user.
- No Kubernetes Service or Ingress has been configured.
- Port forwarding is used exclusively for development and testing.

### Related Documentation

- [Container Runtimes and Image Distribution](../docs/architecture/container-runtimes.md)

### Key Learning Outcomes

- Kubernetes port forwarding.
- Application accessibility and service availability.
- HTTP request and response inspection.
- TCP socket inspection using ss.
- Static resource delivery through Flask.
- Container image distribution across Kubernetes nodes.

### Status

Exercise 1.5 — Completed.

## Exercise 1.6 — The Project, Step 4

Sentinel now serves HTTP through a [NodePort Service](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.6/the_project/manifests/service.yaml).
The application still uses `todo-app:1.5`. This exercise changes how clients
reach the existing Deployment. Access stays available after the terminal
closes while the cluster and application are running.

### Reproduce the deployment

Run the commands from `the_project/` at Git tag `1.6`. The lab uses Docker
Engine in Debian on WSL2, k3d 5.9.0 and a cluster named `dwk`.

For a fresh lab, create the cluster once. Skip this block if `dwk` already
exists with these port mappings. The API and application ports bind to
IPv4 loopback. Port 8081 is reserved for a later Ingress exercise.

```bash
k3d cluster create dwk \
    --servers 1 --agents 2 \
    --image rancher/k3s:v1.35.5-k3s1 \
    --api-port 127.0.0.1:6444 \
    --port "127.0.0.1:8081:80@loadbalancer" \
    --port "127.0.0.1:8082:30080@agent:0" \
    --wait --timeout 180s
```

Build and import the image if it is missing from the nodes.

```bash
docker build -t todo-app:1.5 .
k3d image import todo-app:1.5 -c dwk
```

Apply both manifests and inspect the Service destinations.

```bash
kubectl --context k3d-dwk -n default apply -f manifests/
kubectl --context k3d-dwk -n default rollout status deployment/todo-app --timeout=120s
kubectl --context k3d-dwk -n default get service todo-app-svc
kubectl --context k3d-dwk -n default get endpointslices \
    -l kubernetes.io/service-name=todo-app-svc -o wide
```

### Verify access

Open [Sentinel](http://127.0.0.1:8082/) in a browser or check the page title.

```bash
curl -fsS --max-time 5 http://127.0.0.1:8082/ | grep -F '<title>Sentinel | Todo App</title>'
```

| Entry point | How it reaches Sentinel |
|---|---|
| Host `127.0.0.1:8082` | Docker publishes port 30080 on the k3d proxy. NGINX forwards TCP to agent 0 on port 30080. |
| Node `<node-ip>:30080` | The NodePort can route to a ready Pod on any node under the Cluster traffic policy. |
| Same namespace `http://todo-app-svc:80/` | Cluster DNS resolves the Service name to its ClusterIP. |
| Pod destination | The Service selects `app=todo-app` and forwards to Flask on TCP 8080. |

The default configuration requests one replica. A temporary three-replica
test recorded 103 successful HTTP responses during a Pod replacement.
See the [test procedure, measurements and limitations](../docs/evidence/exercise-1.6/README.md).

## Exercise 1.8 — The Project, Step 5

Sentinel now serves [the root page](http://127.0.0.1:8081/) through
Traefik. The [Ingress](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.8/the_project/manifests/ingress.yaml) sends requests to
[todo-app-svc](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.8/the_project/manifests/service.yaml) on port 80. The Service resolves
the named target port http to port 8080 on the Todo Pod.

### Reproduce on the dwk cluster

Run from the repository root. The [lab setup](../docs/architecture/kubernetes-networking.md)
publishes port 8081 on loopback. In this exercise Sentinel owns the root
prefix. On a lab upgraded from 1.7, remove only the old Log Output Ingress.
Keep the Log Output Deployment and ClusterIP Service running.

```bash
docker build -t todo-app:1.8 ./the_project
k3d image import todo-app:1.8 -c dwk
kubectl --context k3d-dwk -n default delete ingress log-output-ingress --ignore-not-found
kubectl --context k3d-dwk -n default apply -f the_project/manifests/
kubectl --context k3d-dwk -n default rollout status deployment/todo-app --timeout=120s
bash scripts/cluster-health.sh --todo
```

The [Deployment](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.8/the_project/manifests/deployment.yaml) configures the Flask listener
with HOST and PORT. EXERCISE_VERSION, ACCESS_METHOD and PUBLIC_URL
control the instructions on the page. Changing those labels alone does
not reconfigure Kubernetes routing.

### Validation

The initial routing change preserved both Pod UIDs and the Todo Service
IP. Updating the image later replaced the Todo Pod. During a controlled
rollback and recovery, 563 of 564 samples returned the expected application.
One request returned HTTP 502.

- [Browser screenshot](../docs/screenshots/exercise-1.8-sentinel-ingress.png)
- [Measurements and reproducible analysis](../docs/evidence/exercise-1.8/README.md)
- [Incident 002 and corrected checks](../docs/troubleshooting/002-ingress-health-checks.md)

<a id="exercise-112--persistent-image-cache"></a>

## Exercise 1.12 — The Project, Step 6

Sentinel serves a random 1200 × 1200 JPEG from Lorem Picsum. Open
[Sentinel](http://sentinel.localhost:8081/) through Traefik. The page
shows the image ID, size, UTC save time and time left before renewal.

![Sentinel with its persistent snapshot](../docs/screenshots/exercise-1.12-sentinel-persistent-cache.png)

### Run on the dwk cluster

Start from the repository root with the existing three-node k3d lab.
[Prepare the local volume](../infrastructure/storage/README.md#sentinel-image-storage)
before applying the Deployment. The claim may remain Pending until a Pod uses it.

```bash
(
  set -eu
  docker build -t todo-app:1.12 the_project
  k3d image import todo-app:1.12 --cluster dwk
  lab=(kubectl --context k3d-dwk -n default)
  "${lab[@]}" apply -f the_project/manifests/
  "${lab[@]}" rollout status deployment/todo-app --timeout=180s
  "${lab[@]}" get pvc sentinel-images-pvc
  curl --noproxy '*' --resolve sentinel.localhost:8081:127.0.0.1 -fsS \
    --max-time 45 -D - -o /dev/null http://sentinel.localhost:8081/image
)
```

### How the cache works

The [Flask routes](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.12/the_project/src/the_project/__init__.py) serve HTML on `/` and the snapshot
on `/image`. The [cache](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.12/the_project/src/the_project/image_cache.py) locks the directory's
snapshot operation, validates the JPEG with Pillow and publishes it with
`os.replace`. The file modification time preserves the original expiry across
process and Pod replacements.

| Setting | Deployment value | Purpose |
|---|---|---|
| IMAGE_CACHE_DIR | /data/images | Mounted PVC directory |
| IMAGE_CACHE_TTL | 600 | Seconds from save time until expiry |
| IMAGE_TIMEOUT | 10 | Network timeout in seconds |

| X-Image-Cache | Meaning |
|---|---|
| MISS | First successful download |
| HIT | Existing JPEG still valid |
| REFRESH | Expired JPEG replaced |
| STALE | Last valid JPEG served during an upstream failure or retry delay |

With no usable JPEG and a failed download, `/image` returns HTTP 503 with
`Retry-After: 30`. The readiness probe checks `/` so the UI can still load.
The [browser script](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.12/the_project/src/the_project/static/js/sentinel.js) requests an image
when the visible tab reaches expiry and checks again on visibility changes.
The server refreshes on demand. A closed tab can leave an expired file on disk.

### Local verification

Run these commands from the repository root. The lifecycle test uses simulated
Picsum responses, fresh Python processes and a separate 15-second test TTL.

```bash
cd the_project
uv run --locked python tests/test_image_cache.py
uv run --locked python tests/test_snapshot_lifecycle.py
```

[Deployment](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.12/the_project/manifests/deployment.yaml) · [Claim](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.12/the_project/manifests/persistentvolumeclaim.yaml) · [Lab evidence](../docs/evidence/exercise-1.12/README.md)

## Exercise 1.13 — The Project, Step 7

Open [Sentinel](http://sentinel.localhost:8081/) and enter a todo. Press **Send**
or Enter to append it to the three predefined tasks. Check a task to update
the progress bar. Reloading restores the original list.

![Sentinel todo list through Ingress](../docs/screenshots/exercise-1.13-sentinel-ingress.png)

The [form](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.13/the_project/src/the_project/templates/index.html) limits input to 140 UTF-16
code units using `maxlength`. The [browser script](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.13/the_project/src/the_project/static/js/sentinel.js)
also rejects blank and over-limit submissions and inserts task labels as plain
text. Tasks live in the page. Only the picture cache uses persistent storage.

### Run version 1.13

From the repository root, use the existing dwk cluster with the
[local image volume](../infrastructure/storage/README.md#sentinel-image-storage).
The upgrade reuses the existing claim.

```bash
(
  set -e
  docker build -t todo-app:1.13 the_project
  k3d image import todo-app:1.13 --cluster dwk
  kubectl --context k3d-dwk -n default apply -f the_project/manifests/
  kubectl --context k3d-dwk -n default rollout status deployment/todo-app --timeout=180s
  bash scripts/cluster-health.sh --todo
)
```

[Tests and rollout results](../docs/evidence/exercise-1.13/README.md) · [Deployment](https://github.com/EduardoCG-0093/DevOps-with-Kubernetes/blob/1.13/the_project/manifests/deployment.yaml)

## Exercise 2.2 — The Project, Step 8

Sentinel now loads tasks from a separate [Todo Backend](todo_backend/README.md). The browser sends JSON to the same host that serves the page. Traefik selects the Service by path.

| Request | Service | State |
|---|---|---|
| GET / and static assets | todo-app-svc | Frontend image |
| GET /image | todo-app-svc | JPEG on sentinel-images-pvc |
| GET /todos and POST /todos | todo-backend-svc | List in one Gunicorn worker |

A browser reload fetches the list again. Replacing the frontend preserves the tasks. Restarting the backend process clears them. The image cache has a separate 600-second lifetime.

### Deploy on the existing dwk cluster

Run from the repository root with the exercise 1.12 storage in place, the image PVC bound and Traefik available on port 8081.

```bash
docker build --platform linux/amd64 --provenance=false --load -t todo-backend:2.2 the_project/todo_backend
docker build --platform linux/amd64 --provenance=false --load -t todo-app:2.2 the_project
k3d image import todo-app:2.2 todo-backend:2.2 -c dwk
K=(kubectl --context k3d-dwk -n default)
"${K[@]}" apply -f the_project/todo_backend/manifests/
"${K[@]}" rollout status deployment/todo-backend --timeout=120s
"${K[@]}" apply -f the_project/manifests/service.yaml
"${K[@]}" apply -f the_project/manifests/ingress.yaml
"${K[@]}" apply -f the_project/manifests/deployment.yaml
"${K[@]}" rollout status deployment/todo-app --timeout=120s
```

### Browser validation

Open [Sentinel](http://sentinel.localhost:8081/), enter a task and select Send. Reload the page and compare the displayed tasks with the API response.

```bash
curl --noproxy '*' --resolve sentinel.localhost:8081:127.0.0.1 -fsS http://sentinel.localhost:8081/todos
```

The browser created three tasks with HTTP 201. The following GET returned 200. A separate client retrieved the same three IDs and texts.

![Sentinel displaying tasks from the backend](../docs/screenshots/exercise-2.2-sentinel-todos.png)

### Rollout and state ownership

All 63 sampled requests returned HTTP 200 during the 1.13 to 2.2 transition. The frontend Pod changed and the JPEG retained its SHA-256 digest on the same PVC. A later frontend replacement preserved the backend Pod, its container and all three tasks.

![Frontend version transition](../docs/screenshots/exercise-2.2-rolling-update.png)

[Validation records](../docs/evidence/exercise-2.2/) · [Frontend replacement](../docs/evidence/exercise-2.2/kubernetes/microservice-independence.txt) · [Ingress diagnosis](../docs/troubleshooting/debugging-guide.md#exercise-22--todos-returned-404) · [Release notes](../docs/releases/2.2.md)

![Tasks retained across frontend replacement](../docs/screenshots/exercise-2.2-microservice-independence.png)

## Exercise 2.4 — The Project, Step 9

Sentinel and Todo Backend now run in [project](../infrastructure/namespaces/project.yaml). Both Deployments, both Services, the Ingress and the image claim declare that namespace. The frontend displays 2.4 through `EXERCISE_VERSION`. Both images retain their 2.2 tags.

![Sentinel in project with the three browser-created tasks](../docs/screenshots/exercise-2.4-sentinel-project.png)

### Deploy on a prepared cluster

Run from the repository root. This lab uses k3d cluster `dwk`, Traefik on port 8081 and the storage setup from [Step 6](#exercise-112--the-project-step-6). Check the PV and existing routes first.

```bash
K=(kubectl --context k3d-dwk)
"${K[@]}" get pv sentinel-images-pv
"${K[@]}" get pvc,ingress -A
```

If the PV belongs to `default`, is Released or still has an old claim reference, follow the [storage migration procedure](../docs/operations/persistent-volume-migration.md) first. The following commands assume a free, prepared PV or one already bound to the correct project claim, with no competing Sentinel Ingress. Build and import the images only if missing.

```bash
docker build -t todo-app:2.2 the_project
docker build -t todo-backend:2.2 the_project/todo_backend
k3d image import todo-app:2.2 todo-backend:2.2 -c dwk
```

```bash
K=(kubectl --context k3d-dwk)
"${K[@]}" apply -f infrastructure/namespaces/project.yaml
"${K[@]}" -n project apply -f the_project/todo_backend/manifests/
"${K[@]}" -n project rollout status deployment/todo-backend --timeout=120s
"${K[@]}" -n project apply -f the_project/manifests/persistentvolumeclaim.yaml
"${K[@]}" -n project apply -f the_project/manifests/service.yaml
"${K[@]}" -n project apply -f the_project/manifests/deployment.yaml
"${K[@]}" -n project rollout status deployment/todo-app --timeout=120s
"${K[@]}" -n project apply -f the_project/manifests/ingress.yaml
"${K[@]}" -n project get deployments,services,ingress,pvc
```

### Verify the browser and API

Open [Sentinel](http://sentinel.localhost:8081/), add a task and reload the page. Compare the list with the response below. The explicit host mapping also works when WSL cannot resolve `sentinel.localhost`.

```bash
curl --noproxy '*' --resolve sentinel.localhost:8081:127.0.0.1 -fsS http://sentinel.localhost:8081/todos
```

| Check | Observed result |
|---|---|
| Storage | Same PV UID, new claim UID and identical JPEG digest before refresh |
| Cache writes | REFRESH followed by HIT for image 305 |
| API | Three browser POSTs returned 201. Only the project backend held the tasks. |
| Cleanup | All three tasks remained accessible after removal of the old Deployments and Services. |

The tasks reside in backend memory. Restarting that process clears them. Only the JPEG uses persistent storage.

![Final distribution across namespaces](../docs/screenshots/exercise-2.4-namespace-architecture.png)

[Backend checks](todo_backend/README.md#exercise-24--backend-in-project) · [Evidence](../docs/evidence/exercise-2.4/) · [Release notes](../docs/releases/2.4.md)

## Exercise 2.6 — The Project, Step 10

Sentinel and the Todo Backend load their runtime settings from the environment. In the `project` namespace both Deployments import [todo-settings](manifests/configmap.yaml) with `envFrom`. The ConfigMap supplies `HOST`, `PORT`, `TODO_PATH`, `TODO_MAX_LENGTH` and `MAX_CONTENT_LENGTH`.

The [frontend Deployment](manifests/deployment.yaml) sets the public and repository URLs, image source, cache directory, image constraints, timeouts, retry intervals and version. Flask renders the API path and timing values into HTML data attributes. JavaScript reads them from the page and uses the input's `maxLength`. The [backend](todo_backend/README.md#exercise-26--runtime-configuration) enforces the same limit independently.

### Run locally

From the repository root, run each block in a separate Bash terminal. The [local example](local.env.example) configures loopback addresses. The development proxy sends API requests from the frontend to the backend.

```bash
(
    set -ea
    source the_project/local.env.example
    HOST="$TODO_BACKEND_HOST"
    PORT="$TODO_BACKEND_PORT"
    set +a
    uv run --project the_project --locked python -B the_project/todo_backend/main.py
)
```

```bash
(
    set -ea
    source the_project/local.env.example
    set +a
    uv run --project the_project --locked the-project
)
```

Open http://127.0.0.1:9094/ with the example settings. To reproduce the alternative run, override the following values after sourcing the file and before `set +a`. Set the backend overrides before assigning its `PORT`.

| Setting | Local experiment | Kubernetes |
| --- | --- | --- |
| Frontend `PORT` | 9194 | 8080 |
| Backend `PORT` | 9195 | 8080 |
| Local `TODO_BACKEND_PORT` in both shells | 9195 | Traefik routes API requests |
| `TODO_PATH` in both shells | /tasks | /todos |
| `TODO_MAX_LENGTH` in both shells | 80 | 140 |
| Frontend `PUBLIC_URL` | http://127.0.0.1:9194/ | http://sentinel.localhost:8081/ |
| Frontend `TODO_RETRY_MS` | 3000 | 5000 |
| Frontend `IMAGE_SIZE` | 800 | 1200 |
| Frontend `IMAGE_CACHE_TTL` | 120 | 600 |

For the alternative image size, use a separate frontend cache with `IMAGE_CACHE_DIR=$(mktemp -d)`. The local API accepted 79 and 80 characters and rejected 81. The [JPEG check](../docs/evidence/exercise-2.6/application/dynamic-image-size.txt) decoded an 800 × 800 image. Both local servers returned 404 for the previous route.

![Sentinel running with the alternative settings](../docs/screenshots/exercise-2.6-sentinel-alternative.png)

### Test and deploy

Use the existing dwk lab from Step 9 with the image claim bound in `project`. Replacing the backend clears its in-memory tasks. The [recorded deployment](../docs/evidence/exercise-2.6/kubernetes/deployment.txt) started with an empty list.

```bash
uv run --project the_project --locked python -B the_project/todo_backend/tests/test_todos.py
uv run --project the_project --locked python -B the_project/tests/test_runtime_config.py
docker build -t todo-app:2.6 the_project
docker build -t todo-backend:2.6 the_project/todo_backend
k3d image import todo-app:2.6 todo-backend:2.6 -c dwk
K=(kubectl --context k3d-dwk -n project)
"${K[@]}" apply -f the_project/manifests/configmap.yaml
"${K[@]}" apply -f the_project/todo_backend/manifests/
"${K[@]}" rollout status deployment/todo-backend --timeout=120s
"${K[@]}" apply -f the_project/manifests/
"${K[@]}" rollout status deployment/todo-app --timeout=120s
bash scripts/cluster-health.sh --all
```

After changing ConfigMap values, replace the affected Pods to reload their environment. Keep the API path aligned with the [Ingress](manifests/ingress.yaml) and the listening ports aligned with the named container ports. The lab health check expects the deployed settings in the right column above.

Open [Sentinel](http://sentinel.localhost:8081/), create a task and reload. The [health check](../docs/evidence/exercise-2.6/operations/cluster-health.txt) found one valid task, a 140-character form and the mounted cache with a 600-second TTL.

![Sentinel 2.6 through Traefik](../docs/screenshots/exercise-2.6-sentinel-ingress.png)

[Runtime settings](../docs/evidence/exercise-2.6/kubernetes/runtime-environment.txt) · [All evidence](../docs/evidence/exercise-2.6/) · [Release notes](../docs/releases/2.6.md)

## Exercise 2.8 — The Project, Step 11

Sentinel sends requests to `/todos` through Traefik. The backend stores each task's ID and text in PostgreSQL. Checking a task updates progress in the current page. Reloading fetches the saved tasks and resets the checkmarks.

![Sentinel 2.8 with the verification task](../docs/screenshots/exercise-2.8-sentinel.png)

### Storage and configuration

The [database manifest](todo_backend/database/postgres.yaml) defines a single-replica StatefulSet in `project`. Its headless Service resolves as `todo-postgres`. The Pod uses a 1 Gi claim named `data-todo-postgres-0` provisioned by `local-path`. The image cache and the Ping Pong database each have separate storage.

The [backend Deployment](todo_backend/manifests/deployment.yaml) loads connection settings from `todo-db-settings` and the application password from the `app` key in `todo-db-auth`. The helper creates the Secret at deployment time. Keep it with the claim because initialization runs only on an empty database directory.

### Reproduce from the 2.7 lab

Run from the repository root with k3d cluster `dwk` running. Pause writes to the old backend until migration finishes. If tasks exist, the helper saves a private JSON copy under `~/.local/state/dwk/backups/` before importing them. It stops on conflicting data.

```bash
python3 scripts/todo-postgres.py deploy
kubectl --context k3d-dwk -n project get statefulset,pvc,svc
python3 scripts/todo-postgres.py verify
bash scripts/cluster-health.sh --all
```

Verification creates one task and restarts the backend and database in turn. Expect a brief interruption with a single replica. Open [Sentinel](http://sentinel.localhost:8081/) to inspect the saved task.

### Observed results

The initial list was empty. The API returned HTTP 201 with ID 1. SQL and HTTP returned the same ID and text after each replacement. Both Pod UIDs changed and the PVC UID stayed the same. Two HTTP 503 responses occurred after the backend rollout, before the database restart. The subsequent health check found one task.

![SQL and HTTP verification across both Pod replacements](../docs/screenshots/exercise-2.8-persistence.png)

[Backend details](todo_backend/README.md#exercise-28--postgresql-storage) · [Evidence](../docs/evidence/exercise-2.8/) · [Release notes](../docs/releases/2.8.md)

## Exercise 2.9 — The Project, Step 12

The [wiki-reminder CronJob](wiki_job/manifests/cronjob.yaml) runs at minute zero of every hour in UTC in the `project` namespace. The [worker](wiki_job/reminder.py) reads the redirect from Wikipedia's Special:Random and submits `Read <URL>` to the internal Todo Backend Service. It uses the existing API path and text limit from `todo-settings`. Only the backend accesses PostgreSQL.

The worker rejects off-site redirects. If an article URL exceeds the limit, it asks the MediaWiki random API for alternatives. It never truncates the link. The schedule forbids overlapping scheduled Jobs. The worker sends the POST once and the Job has zero retries to reduce duplicates when the outcome of a write is uncertain. Scheduling does not guarantee exactly-once delivery.

### Reproduce from the 2.8 lab

From the repository root with the dwk cluster running, run the offline tests and then deploy the hourly schedule. The helper updates the frontend version label and creates one additional manual Job from the live CronJob template. Each successful manual run adds a real task.

```bash
python3 -B the_project/wiki_job/test_reminder.py
bash scripts/wiki-reminder.sh
kubectl --context k3d-dwk -n project get cronjob wiki-reminder
kubectl --context k3d-dwk -n project get jobs
```

The helper compares the ID and text returned by the POST with the list retrieved through Ingress. Reload [Sentinel](http://sentinel.localhost:8081/) to view the reminder. The manual Job checks the template independently of the next scheduled run.

![Reading reminder in Sentinel](../docs/screenshots/exercise-2.9-sentinel.png)

[Evidence](../docs/evidence/exercise-2.9/) · [Release notes](../docs/releases/2.9.md)
