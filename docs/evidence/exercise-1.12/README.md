# Exercise 1.12 — Sentinel evidence

## What survived Pod replacement?

The replacement Pod found snapshot #499 on disk before the first new HTTP
request. The Pod UID changed while the PV and claim UIDs stayed fixed.
The SHA-256 digest and save time matched. The remaining lifetime decreased
from 259.400 to 221.062 seconds. The 38.338-second interval measures the
time between observations, including the test commands.

| Observation | Evidence |
|---|---|
| Local tests | [Cache tests](application/image-cache-tests.txt) · [Process lifecycle](application/snapshot-lifecycle.txt) |
| Container | [Inspection](docker/image-inspection.txt) · [Offline packaging](docker/container-packaging.txt) |
| Storage | [Before](storage/before-storage.txt) · [Waiting](storage/wait-for-first-consumer.txt) · [Transition](storage/pvc-binding-transition.txt) · [Bound](storage/after-binding.txt) · [Mount](storage/container-mount.txt) |
| Kubernetes | [Before](kubernetes/before-persistent-cache.txt) · [After](kubernetes/after-persistent-cache.txt) · [Process identity](security/container-security-context.txt) |
| Snapshot #499 | [MISS](cache/first-request.txt) · [HIT](cache/second-request.txt) · [Hashes](cache/image-integrity.txt) · [Files](cache/storage-content.txt) · [Replacement](cache/pod-replacement.txt) |
| Expiration | [Initial timeout](cache/expiration-monitor-timeout.txt) · [Analysis](cache/expiration-analysis.txt) · [Subsequent HIT](cache/after-refresh.txt) · [Files and logs](cache/after-expiration.txt) |
| Operations | [Cluster health](operations/cluster-health.txt) · [Version samples](operations/sentinel-version.csv) |

## When did the photo change?

Snapshot #931 expired at 06:12:14.785 UTC. The passive monitor stopped
before #62 was saved at 06:15:17.466 UTC. The interval between saves was
782.681 seconds. The next recorded check reused #62. In a later cycle,
DevTools showed a fetch initiated by sentinel.js and the server logged
HTTP 200 at 06:25:19 UTC. The volume then held #379. This later cycle is
consistent with automatic renewal. The first delay remains unexplained.

All five sampled HTML responses returned HTTP 200 and identified version
1.12. Mean latency was 6.766 ms for this small local sample.

## Screenshots

- [Waiting](../../screenshots/exercise-1.12-wait-for-first-consumer.png) · [Binding](../../screenshots/exercise-1.12-pvc-binding.png)
- [Image integrity](../../screenshots/exercise-1.12-image-integrity.png) · [Replacement](../../screenshots/exercise-1.12-pod-replacement.png)
- [Initial UI](../../screenshots/exercise-1.12-sentinel-persistent-cache.png) · [Refreshed UI](../../screenshots/exercise-1.12-sentinel-cache-refresh.png)
- [Passive monitor](../../screenshots/exercise-1.12-expiration-monitor.png) · [Timeout](../../screenshots/exercise-1.12-expiration-timeout.png)
- [Page visibility](../../screenshots/exercise-1.12-browser-visibility.png) · [JavaScript fetch](../../screenshots/exercise-1.12-automatic-fetch.png)
