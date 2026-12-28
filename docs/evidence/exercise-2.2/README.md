# Exercise 2.2 — Validation records

Start with the [browser-created tasks](kubernetes/browser-created-todos.txt) and [request log](kubernetes/backend-browser-requests.txt). The [replacement test](kubernetes/microservice-independence.txt) compares the frontend and backend identities and the task list.

The two 404 records document the initial Ingress fault. The [corrected trace](kubernetes/ingress-routing-after-fix.txt) confirms that Gunicorn received the request.

The baseline summary was regenerated from the original CSV. The initial persistence checker skipped its snapshot because only 80.751 seconds remained. The missing-baseline traceback records that failed attempt. The [recovered comparison](kubernetes/rolling-update-persistence.txt) uses the pre-rollout terminal output and the post-rollout file on the mounted volume. It confirms identical bytes on disk, without establishing a post-rollout HTTP cache hit.

## Application

- [backend-tests.txt](application/backend-tests.txt)
- [local-api.txt](application/local-api.txt)

## Docker

- [backend-build.txt](docker/backend-build.txt)
- [container-runtime.txt](docker/container-runtime.txt)
- [frontend-build.txt](docker/frontend-build.txt)
- [image-inspection.txt](docker/image-inspection.txt)

## Kubernetes

- [backend-browser-requests.txt](kubernetes/backend-browser-requests.txt)
- [backend-deployment.txt](kubernetes/backend-deployment.txt)
- [backend-internal-http.txt](kubernetes/backend-internal-http.txt)
- [backend-networking.txt](kubernetes/backend-networking.txt)
- [backend-startup.txt](kubernetes/backend-startup.txt)
- [before-deployment.txt](kubernetes/before-deployment.txt)
- [before-ingress.txt](kubernetes/before-ingress.txt)
- [browser-created-todos.txt](kubernetes/browser-created-todos.txt)
- [frontend-replacement.txt](kubernetes/frontend-replacement.txt)
- [frontend-rollout.txt](kubernetes/frontend-rollout.txt)
- [image-import.txt](kubernetes/image-import.txt)
- [image-verification.txt](kubernetes/image-verification.txt)
- [ingress-correction.txt](kubernetes/ingress-correction.txt)
- [ingress-diagnosis.txt](kubernetes/ingress-diagnosis.txt)
- [ingress-get-todos-404.txt](kubernetes/ingress-get-todos-404.txt)
- [ingress-migration.txt](kubernetes/ingress-migration.txt)
- [ingress-routing-after-fix.txt](kubernetes/ingress-routing-after-fix.txt)
- [ingress-routing-before-fix.txt](kubernetes/ingress-routing-before-fix.txt)
- [manifests-dry-run.txt](kubernetes/manifests-dry-run.txt)
- [microservice-independence.txt](kubernetes/microservice-independence.txt)
- [monitor-baseline-summary.txt](kubernetes/monitor-baseline-summary.txt)
- [monitor-baseline.csv](kubernetes/monitor-baseline.csv)
- [rolling-update-persistence-missing-baseline.txt](kubernetes/rolling-update-persistence-missing-baseline.txt)
- [rolling-update-persistence.txt](kubernetes/rolling-update-persistence.txt)
- [rolling-update-summary.txt](kubernetes/rolling-update-summary.txt)
- [rolling-update.csv](kubernetes/rolling-update.csv)
- [todos-after-replacement.txt](kubernetes/todos-after-replacement.txt)
- [todos-before-replacement.txt](kubernetes/todos-before-replacement.txt)

## Screenshots

- [backend-networking](../../screenshots/exercise-2.2-backend-networking.png)
- [browser-network](../../screenshots/exercise-2.2-browser-network.png)
- [docker-runtime](../../screenshots/exercise-2.2-docker-runtime.png)
- [image-verification](../../screenshots/exercise-2.2-image-verification.png)
- [ingress-routing-404](../../screenshots/exercise-2.2-ingress-routing-404.png)
- [ingress-routing-fixed](../../screenshots/exercise-2.2-ingress-routing-fixed.png)
- [microservice-independence](../../screenshots/exercise-2.2-microservice-independence.png)
- [rolling-update-persistence](../../screenshots/exercise-2.2-rolling-update-persistence.png)
- [rolling-update](../../screenshots/exercise-2.2-rolling-update.png)
- [sentinel-empty](../../screenshots/exercise-2.2-sentinel-empty.png)
- [sentinel-local](../../screenshots/exercise-2.2-sentinel-local.png)
- [sentinel-todos](../../screenshots/exercise-2.2-sentinel-todos.png)

## Operations

[Integrated cluster health checks](operations/cluster-health.txt)

[Sentinel architecture](../../architecture/sentinel-2.2.md)
