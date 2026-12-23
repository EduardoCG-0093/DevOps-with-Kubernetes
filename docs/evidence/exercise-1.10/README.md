# Exercise 1.10 validation

The [Pod specification](../../../log_output/manifests/deployment.yaml) defines the
shared volume. The following experiments document its lifecycle in this lab.

| Experiment | Observation |
| --- | --- |
| [Docker volume](docker/persistence-validation.txt) | The recreated Writer appended to all 86 original records. |
| [Reader restart](kubernetes/reader-restart.txt) | The file grew from 128 to 202 records with one Writer UUID. |
| [Writer restart](kubernetes/writer-restart.txt) | The first 292 records remained intact. The UUID changed at line 326. |
| [Pod replacement](kubernetes/pod-replacement-report.md) | The last old HTTP response contained 659 records. The first new response contained one. |

The [Writer restart sample](kubernetes/writer-restart-analysis.txt) recorded
four HTTP 503 responses in 120 requests. During replacement the monitor observed
ten HTTP 503 responses in 480 requests. Both percentages describe test windows.

[Mounts](kubernetes/shared-volume-mounts.txt) · [Process security](security/container-security-context.txt)

![New log after Pod replacement](../../screenshots/exercise-1.10-after-pod-replacement.png)
