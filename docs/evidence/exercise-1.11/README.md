# Exercise 1.11 — Validation

[Ping Pong tests](application/ping-pong-tests.txt) and [Reader tests](application/log-reader-tests.txt)
covered 17 local checks. The [claim](storage/pvc-binding-transition.txt) moved from Pending to Bound.
[Both Pods](storage/pvc-shared-consumers.txt) used the local PV with [different mount permissions](storage/volume-mount-permissions.txt).

| Check | Result |
|---|---|
| [Ingress requests](integration/shared-counter-validation.txt) | pong 0, pong 1 and pong 2 advanced the count to 3 |
| [Ping Pong replacement](lifecycle/ping-pong-validation.txt) | The new process recovered 3 |
| [Log Output replacement](lifecycle/log-output-validation.txt) | A new Writer UUID and fresh log history appeared. The count remained 3 |
| [Health checks](operations/read-only-validation.txt) | The counter stayed at 3 |

[Binding](../../screenshots/exercise-1.11-pvc-binding.png) · [Initial count](../../screenshots/exercise-1.11-initial-counter.png) · [Three requests](../../screenshots/exercise-1.11-shared-counter.png) · [After replacement](../../screenshots/exercise-1.11-after-pod-replacement.png)
