# Sentinel 2.2 — Request routing and state

The browser loads the page and JavaScript from Sentinel. JavaScript uses the relative URL `/todos` on the same origin. In Kubernetes, Traefik sends those requests directly to the API. The frontend Pod can be replaced without interrupting the backend process.

| Browser request | Ingress prefix | Service | Target |
|---|---|---|---|
| GET /, /static/* or /image | / | todo-app-svc:80 | todo-app:8080 |
| GET or POST /todos | /todos | todo-backend-svc:80 | todo-backend:8080 |

Both routes use the host `sentinel.localhost`. In local development, Flask on port 9094 proxies task requests to port 9095 on the same machine. The [Ingress](../../the_project/manifests/ingress.yaml) takes over that responsibility in the cluster.

## What survives replacement?

| State | Owner | Frontend replacement | Backend process restart |
|---|---|---|---|
| Cached JPEG | sentinel-images-pvc | Retained on the mounted volume | Unaffected |
| Task IDs and text | One Gunicorn worker | Retained in backend memory | Lost |
| Checkbox progress | Browser page | Unchanged until page reload | No server-side record |

The snapshot can remain on disk after its 600-second lifetime. A request to /image may refresh it. During the [1.13 to 2.2 rollout](../evidence/exercise-2.2/kubernetes/rolling-update-summary.txt), all 63 samples returned HTTP 200. The [recovered comparison](../evidence/exercise-2.2/kubernetes/rolling-update-persistence.txt) found the same JPEG digest and claim UID.

After three tasks were created, a [separate frontend restart](../evidence/exercise-2.2/kubernetes/microservice-independence.txt) preserved the backend container and all three IDs and texts. The [Docker restart test](../evidence/exercise-2.2/docker/container-runtime.txt) demonstrated why restarting the backend itself clears the list.

## Operational checks

Run `bash scripts/cluster-health.sh --todo` from the repository root. The check reads the form, probes GET /todos through Ingress and inspects the mounted cache without requesting /image. An empty task list is valid. For a 404, compare the [request traces](../troubleshooting/debugging-guide.md#exercise-22--todos-returned-404) before changing the Deployment.
