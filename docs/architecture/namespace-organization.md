# Cluster organization at exercise 2.4

Traefik selects the Ingress by host and path. Each Ingress references Services in its own namespace.

| Namespace | Entry point | Service | State |
|---|---|---|---|
| project | sentinel.localhost:8081/ | todo-app-svc | Cached JPEG on sentinel-images-pvc |
| project | sentinel.localhost:8081/todos | todo-backend-svc | Tasks in one worker's memory |
| exercises | 127.0.0.1:8081/ | log-output-svc | Writer and Reader share an emptyDir |
| exercises | 127.0.0.1:8081/pingpong | ping-pong-svc | Counter in process memory |

The historical `dwk-shared-pvc` remains in `default`. Neither application group uses it. The PV and StorageClass have cluster scope. The claim that mounts the Sentinel volume belongs to `project`.

## DNS and health checks

The Reader calls `ping-pong-svc/pings` within `exercises`. The lab health check also probes `log-output-svc.exercises` from the Sentinel Pod. That cross-namespace request tests connectivity and does not participate in the browser's normal task flow.

[Shared namespace settings](../../scripts/cluster-namespaces.sh) select the targets independently of the current kubens selection. With both applications deployed, run the checks from the repository root.

```bash
kubectl --context k3d-dwk get deployments,services,ingress,pvc -A
bash scripts/cluster-health.sh --all
```

![Final cluster inventory](../screenshots/exercise-2.4-final-organization.png)

[Deployment guide](../../the_project/README.md#exercise-24--the-project-step-9) · [Storage procedure](../operations/persistent-volume-migration.md) · [Health results](../evidence/exercise-2.4/operations/cluster-health.txt)
