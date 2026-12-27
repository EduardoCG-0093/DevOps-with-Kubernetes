# Exercise 2.1 — Connecting pods

[Log Reader](../../../log_output/reader/main.py) requests `http://ping-pong-svc/pings` for each GET /. [Ping Pong](../../../ping_pong/main.py) returns the current count as plain text. Only GET /pingpong increments it. With one replica, the first request returns `pong 0` and the next read shows 1.

The [Reader deployment](../../../log_output/manifests/deployment.yaml) keeps the Writer log in a Pod-local emptyDir. The [Ping Pong deployment](../../../ping_pong/manifests/deployment.yaml) keeps its counter in memory. Neither mounts dwk-shared-pvc. The unused claim was retained for rollback. Sentinel's image volume is independent.

## Reproduce with the lab images

From the repository root, build the updated images and load them into the existing dwk cluster. The lab already has Traefik and the two Services. Verify imports on each node before deploying.

```bash
docker build --platform linux/amd64 --provenance=false --load -t ping-pong:2.1 ping_pong
docker build --platform linux/amd64 --provenance=false --load -t log-reader:2.1 log_output/reader
docker build --platform linux/amd64 --provenance=false --load -t log-writer:1.10 log_output/writer
k3d image import -c dwk ping-pong:2.1 log-reader:2.1 log-writer:1.10
K=(kubectl --context k3d-dwk -n default)
"${K[@]}" apply -f ping_pong/manifests/
"${K[@]}" rollout status deployment/ping-pong --timeout=120s
"${K[@]}" apply -f log_output/manifests/
"${K[@]}" rollout status deployment/log-output --timeout=120s
curl -fsS http://127.0.0.1:8081/
curl -fsS http://127.0.0.1:8081/pingpong
curl -fsS http://127.0.0.1:8081/
bash scripts/cluster-health.sh --all
```

## Observations

- [Local tests](application/http-counter-tests.txt) and [process recovery](application/process-recovery.txt) exercise concurrent increments, invalid replies and provider outages.
- [Node inventory](kubernetes/image-verification.txt) confirms the three image configurations on all three nodes. The recorded import used single-platform Docker archives and ctr in the k8s.io namespace.
- [Ingress](kubernetes/ingress-http-validation.txt) showed 0 → 1 → 2 → 3. [Cross-node requests](networking/cross-node-http.txt) returned 3 five times. [Provider logs](networking/request-correlation.txt) show the Reader IP.
- [Consumer replacement](resilience/consumer-resilience.txt) changed the Writer UUID and preserved the count. An unsupported wait flag in the [initial command](resilience/log-output-restart.txt) was followed by a [successful verification](resilience/log-output-restart-verification.txt).
- The [first provider test](resilience/provider-resilience-race-condition.txt) received a transitional 200 after ready endpoints disappeared. The [repeat](resilience/provider-resilience.txt) waited for Pod removal. The Reader returned 503 and failed readiness. Ingress then reported 503 with no available server. The same Reader recovered to 200 with a new provider and count 0.
- [Final health check](operations/cluster-health.txt) verified both applications and Sentinel.

![Log Output after three requests](../../screenshots/exercise-2.1-log-output-browser.png)
![Provider recovery](../../screenshots/exercise-2.1-provider-resilience.png)
