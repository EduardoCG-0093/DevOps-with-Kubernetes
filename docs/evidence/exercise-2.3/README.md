# Exercise 2.3 — Keep them separated

The final inventory places Log Output and Ping Pong in `exercises`. Sentinel and Todo Backend remain in `default`. The application images and persistent volumes were unchanged.

![Final cluster organization](../../screenshots/exercise-2.3-final-organization.png)

## Migration record

1. Capture the [initial layout](namespaces/before-migration.txt), [create exercises](namespaces/namespace-creation.txt) and [validate the manifests](namespaces/manifests-dry-run.txt).
2. Verify [image availability](kubernetes/image-availability.txt). Deploy [Ping Pong](kubernetes/ping-pong-deployment.txt) and [Log Output](kubernetes/log-output-deployment.txt) in parallel with the [original workloads](kubernetes/parallel-deployments.txt).
3. Compare [Pod search domains](networking/resolv-conf.txt), [eight DNS resolutions](networking/dns-resolution.txt) and [eight HTTP responses](networking/cross-namespace-http.txt). The [counter experiment](networking/counter-independence.txt) showed independent state.
4. Compare the [external and internal UUIDs](kubernetes/before-ingress-migration.txt) and [preview the switch](kubernetes/ingress-preview.txt). Remove the old Ingress and create its replacement in exercises. The [migration log](kubernetes/ingress-migration.txt) records two transient 404 responses. The exact interruption duration was not measured. The temporary recovery file was local to that run.
5. Verify [both applications through Traefik](kubernetes/after-ingress-migration.txt), [preview cleanup](kubernetes/cleanup-preview.txt), then [remove only the four old resources](kubernetes/legacy-cleanup.txt). Check the [final inventory](kubernetes/final-organization.txt).

## Operational checks

The [namespace configuration](operations/namespace-configuration.txt) includes a simulated future layout. Compare health [before migration](operations/health-before-migration.txt), [during parallel operation](operations/health-parallel-deployment.txt), [before cleanup](operations/health-before-cleanup.txt) and [after cleanup](operations/cluster-health.txt). The final check read the counter at 4.

## Screenshots

[Initial state](../../screenshots/exercise-2.3-before-migration.png) · [Configuration](../../screenshots/exercise-2.3-namespace-configuration.png) · [Parallel workloads](../../screenshots/exercise-2.3-parallel-deployments.png) · [DNS](../../screenshots/exercise-2.3-dns-resolution.png) · [HTTP](../../screenshots/exercise-2.3-cross-namespace-http.png) · [Counters](../../screenshots/exercise-2.3-counter-independence.png) · [Ingress switch](../../screenshots/exercise-2.3-ingress-migration.png) · [Browser](../../screenshots/exercise-2.3-log-output-browser.png) · [Health](../../screenshots/exercise-2.3-cluster-health.png)
