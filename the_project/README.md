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
