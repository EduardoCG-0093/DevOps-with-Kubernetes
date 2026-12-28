# Architecture

Technical documentation describing the infrastructure,
components, and architectural decisions behind the
Kubernetes laboratory.

## Documentation Index

| Topic | Description |
|---|---|
| [Container Runtimes and Image Distribution](container-runtimes.md) | Docker Engine, containerd, runc, image distribution, and workload execution in k3d. |
| [Kubernetes Networking](kubernetes-networking.md) | Port forwarding, NodePort, Service DNS, EndpointSlices and Traefik routing. |

## Scope

- Local Kubernetes infrastructure.
- Container runtime architecture.
- Image management and distribution.
- Component interaction and responsibilities.

This documentation evolves alongside the laboratory as new
Kubernetes concepts and infrastructure components are introduced.

## Shared storage

[Kubernetes storage](kubernetes-storage.md) covers emptyDir and the Log Output Pod.

## Sentinel 2.2

[Todo architecture, request routing and state ownership](sentinel-2.2.md)
