# Log Output

## Exercise 1.1 — Getting Started

A lightweight Python application that generates a random UUID at startup, stores it in memory, and prints it with a UTC timestamp every five seconds.

## Requirements

- Docker Engine
- k3d
- kubectl
- A running Kubernetes cluster

Python is optional on the host because the application includes its own Python runtime through Docker.

## Project Structure

```
log_output/
├── .dockerignore
├── Dockerfile
├── main.py
├── README.md
└── manifests/
    └── deployment.yaml
```

## Running Locally

Execute the following commands from the `log_output` directory.

### Python

```bash
python3 main.py
```

### Docker

Build the container image:

```bash
docker build -t log-output:1.1 .
```

Run the container:

```bash
docker run --rm --name log-output-test log-output:1.1
```

## Kubernetes Deployment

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

## Execution Evidence

The following output was obtained from the running Kubernetes deployment:

```text
2026-12-15T00:27:35.136Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:40.136Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:45.136Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:50.137Z: e9f2930a-ea06-4e50-8a39-e48f63417892
2026-12-15T00:27:55.137Z: e9f2930a-ea06-4e50-8a39-e48f63417892
```

The UUID remains unchanged throughout the application execution, while the timestamp is updated every five seconds.

## Cleanup

Remove the application deployment:

```bash
kubectl delete -f manifests/deployment.yaml
```

## Concepts Practiced

- Container image creation
- Local container images
- Kubernetes Deployments
- ReplicaSets and Pods
- Declarative YAML manifests
- Application logs
- Kubernetes rollout verification
- Local Kubernetes clusters with k3d
