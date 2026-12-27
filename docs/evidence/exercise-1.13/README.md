# Exercise 1.13 — Verification

| Layer | Result | Evidence |
|---|---|---|
| Browser | 25/25 checks passed | [Functional tests](application/browser-functional-tests.txt) |
| Docker | 21/21 checks passed | [Installed package](docker/container-packaging.txt) |
| Docker recreation | 8/8 checks passed | [Photo persistence](docker/container-persistence.txt) |
| Ingress | 14/14 checks passed | [HTML and static assets](kubernetes/ingress-validation.txt) |

## Browser behavior

Start with the three sample tasks. Submit 139 and 140 ASCII characters.
Pasting 141 leaves 140 in the field. Setting 141 through JavaScript exercises
the separate submit guard. Blank entries are rejected. Toggling a checkbox
updates the completed count. Reload to reset the list.

[Local UI](../../screenshots/exercise-1.13-sentinel-local.png) · [Limit](../../screenshots/exercise-1.13-character-limit.png) · [Mobile](../../screenshots/exercise-1.13-sentinel-mobile.png) · [Results](../../screenshots/exercise-1.13-browser-tests.png)

## Rolling update from 1.12 to 1.13

All [56 sampled requests](kubernetes/rolling-update.csv) to `/` returned HTTP 200.
The monitor observed 48 responses from 1.12 and 8 from 1.13. Versions alternated
briefly before five consecutive 1.13 responses. Mean latency was 4.969 ms
and P95 was 8.691 ms. Sampling cannot rule out failures between requests.

The new Pod initially refused a readiness probe, then became ready with zero
restarts. The old Pod showed Error during removal. Its event recorded a normal
stop request without an exit code. The Deployment reached revision 7.

The Pod UID changed while the PV and PVC UIDs stayed the same. The new Pod
served image 109 as a HIT with the same SHA-256 and original save time.
Remaining lifetime decreased from 599.991 to 386.253 seconds.

[Before](kubernetes/before-rolling-update.txt) · [After](kubernetes/after-rolling-update.txt) · [Monitor](kubernetes/rolling-update-summary.txt) · [Cache](kubernetes/rolling-update-persistence.txt) · [Rollout screenshot](../../screenshots/exercise-1.13-rolling-update.png) · [Ingress screenshot](../../screenshots/exercise-1.13-sentinel-ingress.png)
