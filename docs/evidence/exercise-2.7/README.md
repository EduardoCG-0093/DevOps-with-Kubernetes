# Exercise 2.7 — PostgreSQL counter persistence

| Observation | Evidence |
|---|---|
| Initial workload and storage inventory | [Before migration](kubernetes/before-postgres.txt) |
| PostgreSQL ready, claim bound and migration verified at 0 | [Deployment](kubernetes/postgres-deployment.txt) |
| One increment and two Pod replacements | [Verification](kubernetes/persistence.txt) |
| Read-only database and HTTP checks | [Cluster health](operations/health.txt) |

The saved run started at 1. After the increment, SQL and HTTP agreed on 2.
Three HTTP 503 responses were recorded during recovery. Both Pod UIDs changed.
The PVC UID remained `ea892a65-d049-4d35-8cd1-62106fbc95ab`.

![Persistence verification](../../screenshots/exercise-2.7-persistence.png)

[Ping Pong guide](../../../ping_pong/README.md#exercise-27--stateful-applications)
