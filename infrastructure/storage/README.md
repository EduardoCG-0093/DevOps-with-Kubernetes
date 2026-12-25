# Local storage for the dwk lab

## Shared counter storage for exercise 1.11

Run from the repository root in the existing dwk cluster with Traefik on 127.0.0.1:8081.
The [StorageClass](storageclass.yaml) waits for a consumer. The [static PV](persistentvolume.yaml)
selects k3d-dwk-agent-0. Both Pods use the same [claim](../../shared/manifests/persistentvolumeclaim.yaml)
in default on this node. Ping Pong writes the counter and Log Reader reads it.

## Prepare the node and deploy

```bash
(
  set -eu
  docker exec k3d-dwk-agent-0 sh -ec '
    d=/var/lib/dwk/storage/shared
    if [ ! -e "$d" ]; then
      mkdir -p "$d"
      chown 10001:10001 "$d"
      chmod 0750 "$d"
    fi
  '
  docker exec --user 10001:10001 k3d-dwk-agent-0 test -w /var/lib/dwk/storage/shared
  docker build -t ping-pong:1.11 ping_pong
  docker build -t log-reader:1.11 log_output/reader
  docker build -t log-writer:1.10 log_output/writer
  k3d image import ping-pong:1.11 log-reader:1.11 log-writer:1.10 -c dwk
  lab=(kubectl --context k3d-dwk -n default)
  "${lab[@]}" apply -f infrastructure/storage/storageclass.yaml -f infrastructure/storage/persistentvolume.yaml -f shared/manifests/
  "${lab[@]}" apply -f ping_pong/manifests/
  "${lab[@]}" rollout status deployment/ping-pong --timeout=120s
  "${lab[@]}" apply -f log_output/manifests/
  "${lab[@]}" rollout status deployment/log-output --timeout=120s
  "${lab[@]}" describe pvc dwk-shared-pvc
)
```

GET / shows the current count. Each GET /pingpong adds one. Existing data survives Pod
replacement. The node stores the directory in its writable container layer. Removing the k3d
node can destroy the data even with the Retain policy. Replacing Log Output clears its
separate emptyDir log history.

## Sentinel image storage

Run once from the repository root. The lab uses a separate directory on
`k3d-dwk-agent-1`. Preserve existing images and permissions on subsequent runs.

```bash
(
  set -eu
  node=k3d-dwk-agent-1
  path=/var/lib/dwk/storage/sentinel-images
  docker exec "$node" sh -ec '
    test ! -L "$1"
    if [ ! -e "$1" ]; then
      mkdir -p "$1"
      chown 10001:10001 "$1"
      chmod 0750 "$1"
    fi
    test -d "$1"
  ' sh "$path"
  docker exec --user 10001:10001 "$node" sh -ec 'test -r "$1" && test -w "$1" && test -x "$1"' sh "$path"
  kubectl --context k3d-dwk apply -f infrastructure/storage/storageclass.yaml \
    -f infrastructure/storage/sentinel-images-pv.yaml \
    -f the_project/manifests/persistentvolumeclaim.yaml
)
```

The [static PV](sentinel-images-pv.yaml) selects agent-1. The
[Sentinel claim](../../the_project/manifests/persistentvolumeclaim.yaml)
selects the label `storage=sentinel-images`. Deploy [Sentinel](../../the_project/README.md)
to trigger binding. Retain preserves the PV for manual reclamation after claim
deletion. Removing the Docker node can still destroy the directory.
