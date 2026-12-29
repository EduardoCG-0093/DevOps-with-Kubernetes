# Exercise 2.5 — Evidence

[Deployment and reproduction](../../../log_output/README.md#exercise-25--documentation-and-configmaps) · [Release notes](../../releases/2.5.md)

Nine HTTP tests and one process recovery test passed. The Reader observed the projected file at +27.7 s with zero restarts. A replacement Pod picked up the new environment value. Both original values were restored and the final cluster checks passed.

## Application

- [ConfigMap tests](application/configmap-tests.txt)
- [Process recovery](application/process-recovery.txt)

## Docker

- [Image inspection](docker/image-inspection.txt)
- [Reader build](docker/reader-build.txt)

## Kubernetes

- [Before ConfigMap](kubernetes/before-configmap.txt)
- [Image import](kubernetes/image-import.txt)
- [Image verification](kubernetes/image-verification.txt)
- [Ingress response](kubernetes/ingress-response.txt)
- [Manifests dry run](kubernetes/manifests-dry-run.txt)
- [Original pods](kubernetes/original-pods.txt)
- [Reader rollout](kubernetes/reader-rollout.txt)

## Configuration

- [ConfigMap creation](configuration/configmap-creation.txt)
- [Dynamic refresh](configuration/dynamic-refresh.txt)
- [Refresh preview](configuration/refresh-preview.txt)
- [Runtime configuration](configuration/runtime-configuration.txt)

## Operations

- [Cluster health](operations/cluster-health.txt)
- [Health after refresh](operations/health-after-refresh.txt)

## Screenshots

- [Before ConfigMap](../../screenshots/exercise-2.5-before-configmap.png)
- [ConfigMap creation](../../screenshots/exercise-2.5-configmap-creation.png)
- [Dynamic refresh 1](../../screenshots/exercise-2.5-dynamic-refresh_1.png)
- [Dynamic refresh 2](../../screenshots/exercise-2.5-dynamic-refresh_2.png)
- [Image verification](../../screenshots/exercise-2.5-image-verification.png)
- [Log output browser](../../screenshots/exercise-2.5-log-output-browser.png)
- [Runtime configuration](../../screenshots/exercise-2.5-runtime-configuration.png)
