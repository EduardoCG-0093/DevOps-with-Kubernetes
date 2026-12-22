# Exercise 1.8 — Sentinel through Traefik

The [Ingress](../../../the_project/manifests/ingress.yaml) routes the root
prefix to todo-app-svc on port 80. Its named target port resolves to 8080.
The browser used [localhost port 8081](http://127.0.0.1:8081/).

## Routing change

The [before](pods-before.txt) and [after](pods-after.txt) snapshots matched
for Pod UID, IP, node and restart count. The Service retained its UID and
ClusterIP (10.43.237.55) when it changed from NodePort to ClusterIP.
These snapshots cover the network migration only. The later image changes
replaced the Todo Pod.

## What the two recordings establish

The [first recording](rolling-update-availability.csv) contains 104 successful
responses showing 1.5. It did not capture the switch to 1.8.

The [controlled rollback and recovery](rollback-recovery-availability.csv)
used a 0.5 s pause between requests. Five consecutive matching UI labels
confirmed each phase. The label comes from the HTML footer. The Deployment
history independently identified the container images.

| Phase | Confirmation sample | UI label |
|---|---:|---|
| Initial state | 5 | 1.8 |
| Rollback | 459 | 1.5 |
| Declarative recovery | 564 | 1.8 |

Of 564 samples, 458 showed 1.8 and 105 showed 1.5. One request returned
HTTP 502. The observed success rate was 99.82%. There were no transport
errors. Successful samples averaged 6.815 ms, with P50 6.904 ms,
P95 8.675 ms and P99 10.559 ms (nearest rank).

At 2026-12-22 23:21:35.119 UTC, request 556 returned 502. Request 557
returned 200 with 1.5, then samples 558–560 showed 1.8, 1.5 and 1.8.
The recording does not establish the duration or cause of the failure.
The final Deployment was ready on revision 4 with endpoint 10.42.2.13:8080.

## Reproduce the analysis from the repository root

```bash
python3 scripts/rollout-monitor.py \
  --analyze docs/evidence/exercise-1.8/rollback-recovery-availability.csv \
  --expect 1.8 1.5 1.8 --stable 5
```

Exit code 1 is expected for this recording because the sequence completed
with a failed request. Keep the original CSV when comparing future runs.

## Health checks after migration

The old Log Output check accepted Sentinel's HTTP 200 on port 8081.
The old Todo check still queried the retired NodePort mapping on 8082.
The updated [health script](../../../scripts/cluster-health.sh) checks the
Sentinel title through Ingress and checks the internal Log Output Service
from the Todo Pod. The latter requires kubectl exec access and Python in
that Pod. A failure can also indicate a problem with that probe path.

![Sentinel on port 8081](../../screenshots/exercise-1.8-sentinel-ingress.png)
