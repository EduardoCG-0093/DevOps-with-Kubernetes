# Exercise 1.6 — NodePort connectivity and Pod replacement

On 19 December 2026, Sentinel returned HTTP 200 for all 103 recorded
requests during a controlled Pod replacement in a local k3d cluster.

[Raw request samples](pod-replacement-availability.csv) · [Deployment and access instructions](../../../the_project/README.md#exercise-16--the-project-step-4)

### What changed during the test

The Service selected Pods labeled `app=todo-app`. Its ClusterIP stayed
at `10.43.237.55` across the observed replacements. The short name
`todo-app-svc` and the full name `todo-app-svc.default.svc.cluster.local`
both resolved to that address from the Log Output Pod. An HTTP request
from that Pod returned the Sentinel page with status 200.

| Experiment | Observation |
|---|---|
| Single replica | After deletion, the Pod moved from server 0 to agent 1. The endpoint changed from `10.42.0.8` to `10.42.1.4`. HTTP worked after recovery. Continuous availability was not measured. |
| Three replicas | One ready endpoint was observed on each node. In a separate 30-request run, Flask logs showed 8, 9 and 13 requests across the three Pods. All 30 returned HTTP 200. |
| Replacement under traffic | The ReplicaSet replaced Pod suffix `fr6mp` with `26hmq` on agent 1. Its IP changed from `10.42.1.4` to `10.42.1.5`. The other two endpoints stayed at `10.42.0.9` and `10.42.2.4`. |
| Cleanup | Reapplying the Deployment restored the desired replica count to one. Both manifests matched the cluster and the NodePort returned HTTP 200. |

### Sampling method

The client issued sequential GET requests to
`http://127.0.0.1:8082/?test=availability&id=N` from Debian on WSL2.
Each curl invocation had a one-second connection timeout and a two-second
total timeout. The loop paused 0.5 seconds after each attempt. One Pod
was deleted while the loop ran. The operator stopped the loop after
103 of the planned 120 requests.

| Metric | Observed value |
|---|---:|
| First to last request start, local time | 00:22:12.086 – 00:23:06.249 |
| Time between first and last sample starts | 54.163 s |
| HTTP 200 responses | 103 / 103 |
| Minimum total request time | 1.973 ms |
| Mean total request time | 3.168 ms |
| 95th percentile, nearest rank | 4.364 ms |
| Maximum total request time | 7.042 ms |

### Recalculate the results

Run from the repository root in Bash. The CSV records curl's total
request time in seconds. The 95th percentile is the 98th ordered value
among 103 successful requests.

```bash
export LC_ALL=C
csv=docs/evidence/exercise-1.6/pod-replacement-availability.csv
awk -F, 'NR > 1 {total++}
    NR > 1 && $3 == 200 {ok++; sum += $4}
    END {if (ok) printf "HTTP 200 %d/%d, mean %.3f ms\\n", ok, total, 1000*sum/ok}' "$csv"

awk -F, 'NR > 1 && $3 == 200 {print $4}' "$csv" | sort -n |
    awk '{a[NR]=$1} END {if (NR) printf "p95 %.3f ms\\n", 1000*a[int((95*NR+99)/100)]}'
```

### Limits of the evidence

The CSV covers the replacement run only. The 30-request distribution
came from a separate log count. The samples contain HTTP status and total
request time. They do not identify the serving Pod or mark the deletion
time. A brief interruption between requests could have gone undetected.
All three nodes shared one physical host. Host failure was outside the test.
