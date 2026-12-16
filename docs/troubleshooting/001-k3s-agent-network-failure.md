# Incident 001 — K3s Agent Network Initialization Failure

## 1. Incident Summary

After a restart of the local laboratory environment, both Kubernetes
worker nodes experienced repeated container restarts.

The Todo App deployment became unavailable, and application logs
could not be retrieved through kubectl.

| Property | Value |
|---|---|
| Date | 2026-12-16 (UTC) |
| Environment | Local Kubernetes laboratory |
| Category | Networking / Infrastructure |
| Status | Recovered |
| Root cause | Not conclusively determined |

## 2. Environment

| Component | Version |
|---|---|
| Host OS | Windows 11 |
| Linux environment | Debian 13 / WSL2 |
| Docker Engine | 29.10.1 |
| k3d | 5.9.0 |
| K3s | 1.35.5 |
| kubectl | 1.35.11 |
| Network backend | Flannel VXLAN |

Cluster topology:

- One server node.
- Two agent nodes.
- One k3d load balancer.

## 3. Symptoms

- Kubernetes agents repeatedly restarted.
- Todo App deployment reported 0/1 available replicas.
- The application pod reported an Unknown status.
- Kubernetes nodes temporarily alternated between Ready and NotReady.
- Application log retrieval returned HTTP 502.

### Observed error

```text
502 Bad Gateway
```

### Agent logs

```text
failed to start networking:
unable to initialize network policy controller:
error getting node subnet:
failed to find interface with specified node ip
```

## 4. Impact

The Todo App deployment became unavailable.

Communication between the Kubernetes control plane and the affected
kubelet was interrupted.

The Kubernetes API remained accessible.

## 5. Investigation

### Kubernetes node status

```bash
kubectl get nodes -o wide
kubectl get deployments
kubectl get pods -o wide
```

### Cluster infrastructure

```bash
k3d cluster list
k3d node list
docker ps -a --filter "name=k3d"
```

Although Kubernetes temporarily reported Ready nodes, Docker
showed both agent containers restarting.

### Docker network inspection

```bash
docker network inspect k3d-k3s-default
```

### Agent logs

```bash
docker logs --tail=40 k3d-k3s-default-agent-0
docker logs --tail=40 k3d-k3s-default-agent-1
```

### Kubernetes events

```bash
kubectl get events -A \
    --sort-by='.metadata.creationTimestamp'
```

### Network interface inspection

```bash
docker exec k3d-k3s-default-agent-0 ip -4 addr show
docker exec k3d-k3s-default-agent-1 ip -4 addr show
```

The investigation included verification of Docker network
addresses, Kubernetes node annotations, Flannel interfaces,
and container restart counters.

## 6. Root Cause Analysis

Both agents reported a failure while initializing the
K3s network policy controller.

Changes in internal Docker network addresses were observed
across laboratory restarts.

A temporary inconsistency between registered Kubernetes node
addresses and available network interfaces was identified as
a possible contributing factor.

The exact underlying cause was not conclusively established.

Related upstream issue:

https://github.com/k3s-io/k3s/issues/12639

## 7. Recovery

An orderly cluster shutdown and startup was performed.

```bash
k3d cluster stop k3s-default

k3d cluster start k3s-default --timeout 120s
```

Agent 1 recovered immediately after the cluster restart.

Agent 0 experienced additional restart attempts before
stabilizing at eight recorded restarts during observation.

No cluster recreation, firewall changes, application code
changes, or network policy disabling were required.

## 8. Validation

```bash
kubectl get nodes
kubectl get deployments
kubectl get pods -o wide
kubectl logs deployment/todo-app --tail=10
kubectl logs deployment/log-output --tail=3
kubectl get --raw='/readyz'
```

### Recovery results

| Validation | Result |
|---|---|
| Kubernetes nodes | 3/3 Ready |
| Todo App deployment | 1/1 Available |
| Log Output deployment | 1/1 Available |
| Application logs | Accessible |
| Kubernetes API readiness | OK |
| Agent restart counters | Stable during observation |

## 9. Preventive Measures

- Perform an orderly cluster shutdown before stopping WSL.
- Verify node availability after laboratory startup.
- Monitor container restart counters.
- Compare Kubernetes node addresses with Docker network assignments
  if networking failures recur.
- Preserve diagnostic information before restarting infrastructure.

These measures are operational recommendations and do not
guarantee that the incident will not recur.

## 10. Lessons Learned

- Kubernetes node readiness may temporarily differ from the
  underlying Docker container state.
- Container restart counters require interpretation over time.
- Kubernetes API availability does not guarantee worker node health.
- Network initialization failures can affect application availability.
- Infrastructure recovery should prioritize minimally disruptive
  actions before resource recreation.
