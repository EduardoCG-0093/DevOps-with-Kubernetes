# Kubernetes storage

## Sharing records in one Pod

The Log Output Pod owns an emptyDir named `shared-logs`. Both containers mount
it at `/data`. The Writer opens the file in append mode and flushes each record.
The Reader reads the entire file on every GET. Only the Reader exposes the named
HTTP port, so the existing Service and Ingress continue to work.

The file survives individual container restarts. Each replacement Pod gets a
separate emptyDir, even if scheduled on the same node. No PVC is required.
The Docker named volume used in local tests is independent of Kubernetes.

The HTTP readiness probe checks that the Reader can return content. Old records
can still be served if the Writer stops. This lab has no log rotation, so file
size, memory use per request and probe traffic grow over time.

[Lifecycle observations](../evidence/exercise-1.10/README.md)

## Exercise 1.12 — Sentinel

The two applications from 1.11 share a counter on agent-0. Sentinel uses an
independent local PV on agent-1. Both pairs use the static `dwk-local` class
with delayed binding. The scheduler accounts for the PV's node affinity.

The Pod mounts `sentinel-images-pvc` at `/data/images`. Its 1 GiB request
participates in volume matching. The backing directory has no separate quota.
Replacing the Pod kept the same file, its save time and the PV and PVC UIDs.
See the [replacement measurements](../evidence/exercise-1.12/cache/pod-replacement.txt).
