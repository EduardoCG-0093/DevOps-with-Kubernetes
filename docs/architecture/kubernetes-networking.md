# Kubernetes networking in the dwk lab

Exercises 1.5–1.7 use three ways to reach a web server from WSL. The same
container port can serve both applications because each Pod has its own
network namespace. Containers within a Pod share that namespace.

| Exercise | Client address | How the request reaches the application |
|---|---|---|
| 1.5 | 127.0.0.1:3003 | kubectl forwards to port 8080 on one selected Todo Pod |
| 1.6 | 127.0.0.1:8082 | k3d forwards to agent-0 on NodePort 30080 for Todo |
| 1.7 | 127.0.0.1:8081 | k3d forwards to port 80 and Traefik matches an HTTP rule for Log Output |

## Host and cluster boundaries

The lab runs in Docker on WSL2. Python binds to 0.0.0.0:8080 inside
each Pod so traffic addressed to its Pod IP can reach the server.
Docker publishes the lab ports on the host loopback interface.
The API uses 127.0.0.1:6444. These are separate listeners.

The original cluster creation command is included for a fresh lab only.
Skip it if dwk already exists.

```bash
k3d cluster create dwk --servers 1 --agents 2 \
  --image rancher/k3s:v1.35.5-k3s1 \
  --api-port 127.0.0.1:6444 \
  --port "127.0.0.1:8081:80@loadbalancer" \
  --port "127.0.0.1:8082:30080@agent:0" \
  --wait --timeout 180s
```

## Two persistent HTTP paths

The diagram shows logical routing. A Service identifies the backend
endpoints. Traefik can connect directly to a Pod endpoint.

```mermaid
flowchart TD
    A["Browser on localhost"] -->|8081| B["k3d NGINX proxy port 80"]
    A -->|8082| C["k3d NGINX proxy port 30080"]
    B --> D["K3s nodes port 80"]
    D --> E["Traefik web entry point"]
    E -->|"Prefix /"| F["log-output-svc port 80"]
    F --> G["Log Output Pod port 8080"]
    C --> H["agent-0 NodePort 30080"]
    H --> I["todo-app-svc"]
    I --> J["Todo Pod port 8080"]
```

Docker listed both published ports on k3d-dwk-serverlb. Inspecting its
NGINX configuration showed that only agent-0 was upstream for 30080.
The Service used externalTrafficPolicy Cluster, allowing a ready Pod on
another node to serve the connection. The port 80 upstream included all
three nodes. The Traefik Service exposes port 80 and its web entry point
listens on 8000 inside the controller Pod.

```bash
docker port k3d-dwk-serverlb
docker exec k3d-dwk-serverlb nginx -T 2>&1 | grep -E 'upstream|listen|proxy_pass|server .*:'
kubectl --context k3d-dwk -n kube-system get service traefik -o wide
```

For a temporary test, run the following command in a separate terminal.
The forwarding session ends when kubectl stops or the selected Pod exits.

```bash
kubectl --context k3d-dwk -n default port-forward --address 127.0.0.1 deployment/todo-app 3003:8080
```

## Finding the backend

CoreDNS resolved both log-output-svc and log-output-svc.default.svc.cluster.local
to 10.43.193.250 from the Todo Pod in the default namespace. The Service
selector matched app=log-output. Its named target port http resolved to
8080 on the Pod. The addresses below are observations from this lab.

| Address | Role |
|---|---|
| 172.19.0.2–4 | Docker network addresses of the three k3d nodes |
| 10.43.0.10 | DNS server from the Pod resolver configuration |
| 10.43.193.250 | ClusterIP of log-output-svc |
| 10.42.0.11 | Log Output Pod IP during validation |

During the rollout, selecting the first Pod in a list returned the
terminating 1.1 Pod at 10.42.2.8. A request failed with errno 113
before HTTP could respond. The new 1.7 Pod answered on loopback,
on its own Pod IP and from the Todo Pod. Use Service DNS for clients.
For diagnosis, compare the EndpointSlice with the current Pods.

```bash
kubectl --context k3d-dwk -n default get pods -l app=log-output -o wide
kubectl --context k3d-dwk -n default describe service log-output-svc
kubectl --context k3d-dwk -n default get endpointslices \
  -l kubernetes.io/service-name=log-output-svc \
  -o jsonpath='{range .items[*].endpoints[*]}{.addresses[0]}{" ready="}{.conditions.ready}{" terminating="}{.conditions.terminating}{"\n"}{end}'
```

In exercise 1.6 the Todo Service kept its IP during Pod replacement.
Three replicas handled 8, 9 and 13 of 30 separate requests. A second
test recorded 103 HTTP 200 responses in 103 samples during replacement.
Brief gaps between samples remain possible. See the
[availability evidence](../evidence/exercise-1.6/README.md).

## Distinguishing routing failures from application errors

| Observation | Interpretation |
|---|---|
| Before the Ingress, GET / returned a 19-byte plain-text 404 | Consistent with Traefik having no matching route |
| After the Ingress, GET / returned 200 and the UUID from the periodic logs | The expected process answered |
| GET /unknown and /api/status returned HTML 404 responses | Both requests appeared in Python logs. The application rejected those paths |
| GET /unknown through internal Service DNS also returned 404 | The error was reproducible without the Ingress |

The rule has no host restriction. Changing the Host header tests HTTP
routing while keeping the TCP destination fixed. All three names returned
the same UUID. This test requires no public DNS records.

```bash
for host in logs.lab.test sentinel.lab.test kubernetes.example.test; do
  curl -fsS --max-time 5 -H "Host: $host" http://127.0.0.1:8081/
done
curl -i --max-time 5 http://127.0.0.1:8081/unknown
kubectl --context k3d-dwk -n default logs deployment/log-output --since=2m
```

A quiet Traefik log window alone cannot establish whether a request
arrived. Check access logging and correlate timestamps with application
logs. A proxy or source NAT can change the address observed by Python.
The peer IP alone cannot identify the original browser.

This lab tested HTTP. A path-only rule supplies no domain for certificate
selection. HTTPS and certificate selection using TLS SNI remain untested.

[Container runtimes](container-runtimes.md) · [Debugging guide](../troubleshooting/debugging-guide.md)

## Exercise 1.8 — Sentinel takes the root route

The earlier table records historical configurations. At tag 1.8 the
[Todo Ingress](../../the_project/manifests/ingress.yaml) owns the hostless
root prefix. Reapplying the entire Log Output manifests directory would
restore a competing rule. Apply only its Deployment and Service here.

| Client | Address | Expected result |
|---|---|---|
| Browser | http://127.0.0.1:8081/ | Sentinel through Traefik |
| Same-namespace Pod | http://todo-app-svc/ | Sentinel through ClusterIP |
| Same-namespace Pod | http://log-output-svc/ | Timestamp and UUID |
| Host | 127.0.0.1 port 8082 | Docker still publishes the port, but Todo no longer uses NodePort 30080 |

The [measurements](../evidence/exercise-1.8/README.md) distinguish the
routing change from the later application rollout.

## Exercise 1.9 — Routing by host and path

Traefik receives HTTP traffic on the lab's published port 8081. The diagram
shows logical backend references. Each Service maps port 80 to the named
container port `http` on 8080.

```mermaid
flowchart TD
    T[Traefik] --> S[Sentinel Ingress]
    T --> L[Shared Ingress]
    S -->|sentinel.localhost| A[todo-app-svc]
    L -->|Exact /pingpong| B[ping-pong-svc]
    L -->|Prefix /| C[log-output-svc]
```

The [host and path matrix](../evidence/exercise-1.9/networking/host-path-routing-matrix.txt)
captures how the two Ingress resources interacted in this lab. On the IP
address, `/pingpong?test=validation` reached Ping Pong. The trailing slash in
`/pingpong/` led to the prefix backend, where Log Output returned 404.
For `sentinel.localhost/pingpong`, the observed response was HTTP 404 with
HTML. Treat this result as specific to the tested controller configuration.

The shared rule has no host constraint. A request sent to loopback with
`Host: laboratorio.invalid` also matched. This test supplied the header
directly and did not require DNS for that name.

[Sentinel browser view](../screenshots/exercise-1.9-sentinel-host.png) · [Shared manifest](../../log_output/manifests/ingress.yaml)
