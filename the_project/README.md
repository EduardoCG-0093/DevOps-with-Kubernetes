# Todo App — The Project

## Overview

A Python-based web application developed as part of the University of Helsinki's DevOps with Kubernetes course.

This application will be progressively extended throughout the course, introducing containerization, Kubernetes networking, persistent storage, microservices, and deployment automation.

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
