# Incident 002 — Stale HTTP checks after the Ingress migration

**Resolved on 2026-12-22** · Exercise 1.8 · Local dwk cluster

## Impact and diagnosis

Both Deployments were available, yet the two application checks gave
misleading results. The old script assumed that a port identified an
application and treated every HTTP 200 as success.

| Check | Observed result | Diagnosis |
|---|---|---|
| Log Output | Exit 0 on port 8081 | Sentinel returned 200 on the route previously used by Log Output. |
| Todo | Exit 1 on port 8082 | The old NodePort was retired. curl exited with 52 and reported 000 because it received no HTTP status. |

The Ingress pointed to todo-app-svc on port 80. The root page contained
the Sentinel title. A request from the Todo Pod to log-output-svc returned
the expected UTC timestamp and UUID. The routing change had left the
monitor configured for the previous exercise.

## Fix and verification

Run from the repository root with the dwk cluster running.

```bash
bash -n scripts/cluster-health.sh
bash scripts/cluster-health.sh
bash scripts/cluster-health.sh --todo
bash scripts/cluster-health.sh --log-output
```

All four commands exited with 0. The [health script](../../scripts/cluster-health.sh)
checks the Sentinel title through Traefik and checks the Log Output media
type and timestamp/UUID format through Service DNS. The internal check
also depends on the Todo Pod, Python, DNS and permission to execute a
command in that Pod. Investigate those dependencies if the probe fails.

## Separate observation during recovery

[Request 556](../evidence/exercise-1.8/README.md) returned HTTP 502 during
the controlled rollout. The next sample succeeded. The cause and duration
remain undetermined. If it recurs, correlate UTC request times with Traefik
logs, Pod readiness and EndpointSlice changes. The health script fix
addresses incorrect reporting only.
