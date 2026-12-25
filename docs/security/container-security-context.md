# Ping Pong runtime identity and permissions

All three local images specified `10001:10001`. In the initial K3s snapshot,
PID 1 in each workload had UID 10001 and primary GID 0. The group membership
alone does not confer UID 0. The snapshots establish the discrepancy but
do not identify which runtime step produced it.

Only the [Ping Pong Deployment](../../ping_pong/manifests/deployment.yaml)
changed in this test. The image remained `ping-pong:1.9`.

| PID 1 field | Baseline | After the rollout |
|---|---|---|
| UID / GID | 10001 / 0 | 10001 / 10001 |
| Groups | 0 | 10001 |
| CapEff | 0 | 0 |
| CapBnd | 00000000a80425fb | 0 |
| NoNewPrivs | 0 | 1 |
| Seccomp | 0 | 2 |

The Pod specifies the UID, GID, non-root requirement and runtime default
seccomp profile. The container drops all capabilities and disables privilege
escalation. The effective capability mask was already zero. The bounding
set changed. Log Output and Sentinel retained their baseline values.

### Verify the running process

```bash
kubectl --context k3d-dwk -n default exec deployment/ping-pong -- id
kubectl --context k3d-dwk -n default exec deployment/ping-pong -- grep -E '^(Uid|Gid|Groups|CapEff|CapBnd|NoNewPrivs|Seccomp):' /proc/1/status
```

[Before](../evidence/exercise-1.9/security/before-hardening.txt) · [After](../evidence/exercise-1.9/security/after-hardening.txt)

Seven internal HTTP requests returned `pong 0` through `pong 6` after the change.
The replacement Pod later reported UID and GID 10001.

## Exercise 1.10 — Log Output

Both containers run as UID and GID 10001 with fsGroup 10001, RuntimeDefault
seccomp, privilege escalation disabled and all capabilities dropped. The Pod
disables automatic ServiceAccount token mounting. The observed directory mode
was 2777. The Reader mount enforced read-only access even with the same UID as
the Writer. [Process evidence](../evidence/exercise-1.10/security/container-security-context.txt).

## Exercise 1.12 — Sentinel

The Pod runs with UID, GID and fsGroup 10001. It disables automatic token
mounting, drops all capabilities, disables privilege escalation and selects
RuntimeDefault seccomp. In this run the directory showed mode 2770 and the
JPEG showed 0600. The Flask process could create and replace files on the mount.

[Runtime identity](../evidence/exercise-1.12/security/container-security-context.txt) · [Mount](../evidence/exercise-1.12/storage/container-mount.txt)
