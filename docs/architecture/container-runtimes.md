# How a local image reaches a Kubernetes Pod

In exercise 1.5, all three nodes had `todo-app:1.5` available while the running Pod still used `todo-app:1.4`. The Deployment explained the difference. Its Pod template still requested version 1.4.

## Lab architecture

Docker Engine runs in Debian on WSL2. k3d creates the K3s nodes as Docker containers. Inside each node, the kubelet communicates with that node's containerd through the Container Runtime Interface (CRI).

```mermaid
flowchart TD
    D["Docker Engine in WSL2"] -->|runs| S["K3s server"]
    D -->|runs| A["K3s agent 0"]
    D -->|runs| B["K3s agent 1"]
    S --> C["Local containerd"]
    A --> E["Local containerd"]
    B --> F["Local containerd"]
    E --> T["todo-app 1.4"]
    F --> L["log-output"]
```

The diagram records placement before the update. Kubernetes can schedule replacement Pods on other eligible nodes.

| Component | Observed value | Role |
|---|---|---|
| Docker Engine | 29.10.1 | Builds application images and runs the lab nodes |
| Host containerd binary | 2.4.2 | Manages images and container lifecycles on the host |
| Host runc | 1.5.3 | Starts isolated container processes as Docker's default low-level runtime |
| K3s node runtime | containerd 2.2.3-k3s1 on all three nodes | Stores images locally and runs Kubernetes workloads |
| Docker Swarm | Inactive | Optional orchestration mode in Docker Engine |

Kubernetes handles orchestration in this lab. It maintains the requested number of replicas and coordinates updates. The host and the nodes can use different containerd versions because they run separate instances.

## Trace the image from build to execution

1. Docker builds the image in the host image store.
2. `k3d image import todo-app:1.5 -c k3s-default` copies it into each node's image store.
3. Applying a change to the Deployment's Pod template triggers a rollout.
4. With `imagePullPolicy: IfNotPresent`, the kubelet can use the image already present on the selected node.

## Reproduce the inspection

Run these read-only checks in Bash from Debian. The first group identifies the runtime at each layer.

```bash
docker info | grep -Ei 'Runtimes:|Default Runtime:|Swarm:'
containerd --version
runc --version
kubectl get nodes -o custom-columns='NODE:.metadata.name,RUNTIME:.status.nodeInfo.containerRuntimeVersion'
```

Compare available images with running containers. An empty filtered container list means neither application was found running on that node if the command succeeded.

```bash
docker image ls todo-app
for node in k3d-k3s-default-{server-0,agent-0,agent-1}; do
    echo "=== $node ==="
    docker exec "$node" crictl images | grep todo-app
    docker exec "$node" crictl ps | grep -E 'todo-app|log-output'
done
```

Compare the requested image with the image reported by each Pod.

```bash
kubectl get deployment todo-app -o jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'
kubectl get pods -l app=todo-app -o custom-columns='POD:.metadata.name,NODE:.spec.nodeName,IMAGE:.status.containerStatuses[0].image,READY:.status.containerStatuses[0].ready'
```

During a rolling update, old and new Pods can coexist. Check rollout status before testing the new page. If the Deployment still requests the previous tag, inspect the manifest before rebuilding or importing the image again.
