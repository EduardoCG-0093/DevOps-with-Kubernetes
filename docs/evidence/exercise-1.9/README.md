# Exercise 1.9 validation

### Routing changes

- [Before](networking/routing-before.txt) and [after](networking/routing-after.txt) isolate the Sentinel host change. The IP returned 404 temporarily, before the shared Ingress existed.
- The [monitor sample](networking/sentinel-host-validation.csv) recorded 10 successful Sentinel 1.8 responses before the shared rule was added.
- Adding the shared Ingress produced identical Pod snapshots ([before](networking/pods-before-shared-ingress.txt), [after](networking/pods-after-shared-ingress.txt)) and Service snapshots ([before](networking/services-before-shared-ingress.txt), [after](networking/services-after-shared-ingress.txt)).
- [Path checks](networking/shared-ingress-routing.txt) and the [host matrix](networking/host-path-routing-matrix.txt) include intentional 404 responses.

### Separate Pod replacement test

After the snapshots, Ping Pong returned `pong 13` before deletion.
The replacement moved from server-0 to agent-0 and the Service endpoint
changed from `10.42.0.16` to `10.42.2.14`. The new Pod served HTTP 200.
The test did not measure uninterrupted availability during replacement.

[Browser evidence](../../../ping_pong/README.md) · [Runtime security comparison](../../security/container-security-context.md)
