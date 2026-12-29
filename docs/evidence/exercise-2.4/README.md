# Exercise 2.4 — Evidence

The final check found two ready Deployments in each application namespace. All three browser-created tasks remained available through the project Ingress after cleanup. The original JPEG matched its backup before cache renewal.

[Step 9](../../../the_project/README.md#exercise-24--the-project-step-9) · [Architecture](../../architecture/namespace-organization.md) · [Transfer and recovery](../../operations/persistent-volume-migration.md)

## Execution records

| Area | Logs |
|---|---|
| Namespaces | [before migration](namespaces/before-migration.txt) · [namespace creation](namespaces/namespace-creation.txt) · [manifests dry run](namespaces/manifests-dry-run.txt) |
| Kubernetes | [image availability](kubernetes/image-availability.txt) · [backend deployment](kubernetes/backend-deployment.txt) · [after migration](kubernetes/after-migration.txt) · [cleanup preview](kubernetes/cleanup-preview.txt) · [legacy cleanup](kubernetes/legacy-cleanup.txt) · [final organization](kubernetes/final-organization.txt) |
| Storage | [storage baseline](storage/storage-baseline.txt) · [physical storage](storage/physical-storage.txt) · [backup integrity](storage/backup-integrity.txt) · [backup verification](storage/backup-verification.txt) · [migration preview](storage/migration-preview.txt) · [volume lifecycle](storage/volume-lifecycle.txt) · [storage migration](storage/storage-migration.txt) · [post migration integrity](storage/post-migration-integrity.txt) · [cache refresh](storage/cache-refresh.txt) |
| Networking | [backend connectivity](networking/backend-connectivity.txt) · [browser created todos](networking/browser-created-todos.txt) · [backend browser requests](networking/backend-browser-requests.txt) · [backend independence](networking/backend-independence.txt) · [final http validation](networking/final-http-validation.txt) |
| Operations | [health before migration](operations/health-before-migration.txt) · [health after migration](operations/health-after-migration.txt) · [cluster health](operations/cluster-health.txt) |

## Screenshots

- [Backend connectivity](../../screenshots/exercise-2.4-backend-connectivity.png)
- [Backend independence](../../screenshots/exercise-2.4-backend-independence.png)
- [Before migration](../../screenshots/exercise-2.4-before-migration.png)
- [Cache refresh](../../screenshots/exercise-2.4-cache-refresh.png)
- [Cluster health](../../screenshots/exercise-2.4-cluster-health.png)
- [Final organization](../../screenshots/exercise-2.4-final-organization.png)
- [Namespace architecture](../../screenshots/exercise-2.4-namespace-architecture.png)
- [Namespace creation](../../screenshots/exercise-2.4-namespace-creation.png)
- [Sentinel project](../../screenshots/exercise-2.4-sentinel-project.png)
- [Storage backup](../../screenshots/exercise-2.4-storage-backup.png)
- [Storage integrity](../../screenshots/exercise-2.4-storage-integrity.png)
- [Storage migration](../../screenshots/exercise-2.4-storage-migration.png)
- [Volume lifecycle](../../screenshots/exercise-2.4-volume-lifecycle.png)
