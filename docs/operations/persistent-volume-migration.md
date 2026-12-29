# Transfer the Sentinel image volume

This record covers the one-time transition from `default` to `project` in k3d cluster `dwk`. A maintenance window was needed because the two claims could not own the same PV simultaneously. A new installation should use the [Step 9 guide](../../the_project/README.md#exercise-24--the-project-step-9).

## Preconditions and backup

Pause writes and close browser tabs. The backend keeps tasks in memory. Check both lists and stop if either contains data that must be transferred. Verify the PV's Retain policy, local path, node affinity and claim UID before releasing anything.

```bash
K=(kubectl --context k3d-dwk)
"${K[@]}" describe pv sentinel-images-pv
"${K[@]}" -n default describe pvc sentinel-images-pvc
"${K[@]}" -n default exec deployment/todo-app -- ls -lan /data/images
"${K[@]}" get pvc,ingress -A
```

Save the current JPEG outside the repository and node. Export the original PVC, frontend Deployment, Service and Ingress definitions for recovery. Keep a checksum inventory and compare the Pod, node and backup copies. The lab verified all five backup files. Docker inspection showed no external mount covering `/var/lib/dwk/storage/sentinel-images` on `k3d-dwk-agent-1`. Keep the external backup if the node is replaced.

## Transfer sequence used in the lab

1. Create `project`, start its backend and check both APIs. Confirm that the destination PVC is absent. Validate the new manifests with server-side dry runs.
2. Scale only the original frontend to zero. Wait until no Pod consumes the source claim. Compare the node digest to the backup again.
3. Remove only `default/sentinel-images-pvc`. Wait for the original PV to reach Released. Preserve the PV, local directory and protection finalizers.
4. Reserve the retained volume for `project/sentinel-images-pvc`. The migration used JSON Patch tests on the PV UID, resource version, Retain policy and former claim UID before replacing the complete claimRef with the new name and namespace. A stale UID must not carry over.
5. Create the [target claim](../../the_project/manifests/persistentvolumeclaim.yaml) with explicit volumeName. Verify Bound on both resources and match the claimRef UID to the new claim UID.
6. Deploy the frontend Service and Deployment. Verify the mounted file before requesting `/image`, which can rotate the expired snapshot. Check the UI version internally, switch the Ingress and verify both external routes.
7. Confirm independent backend state and inspect both task lists again. Retire only the two old Deployments and Services once the old list is empty and the new tasks are accounted for.

![Observed volume lifecycle](../screenshots/exercise-2.4-volume-lifecycle.png)

## Integrity and recovery decisions

The PV retained UID `ed0a2be9-0004-4a5e-a6b7-20e3f4351f35`. The PVC changed from `71ef812c-a36a-464f-a1c4-1b1f4b261d6a` to `a5fe1782-b755-4381-b3fd-ec1c62e67090`. All four checks of `snapshot-660.jpg` produced the same SHA-256.

```text
15ca5de833814a1618be6ef493add5337c3a1e177dba319a037c996a2950f6c9
```

A later refresh replaced that file with snapshot 305. Use the [pre-refresh record](../evidence/exercise-2.4/storage/post-migration-integrity.txt) for the transfer comparison.

| Interruption | Recovery action |
|---|---|
| Original claim still Bound | Verify its UID and file before scaling the original frontend back to one. |
| PV Released or reserved | Keep both frontends stopped. Inspect claimRef and all claims. Resume only with the expected PV identity and a verified backup. |
| Project claim Bound | Prefer completing the project deployment. If reversing, first stop its consumers and preserve current data. Repeat the controlled transfer in reverse with a new claim UID before restoring old routes. |
| Digest mismatch or node loss | Stop writes. Preserve both copies and investigate refresh timestamps. Restore a verified backup to prepared storage only after confirming the destination, permissions and offline state. |

Recovery branches are guidance. The recorded run completed without a restore. The local migration utility did not provide automatic rollback.

[Storage evidence](../evidence/exercise-2.4/) · [Final topology](../architecture/namespace-organization.md)
