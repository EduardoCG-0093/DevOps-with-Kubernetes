# Exercise 2.8 — Todo persistence

| Stage | Recorded result |
|---|---|
| [Deployment](kubernetes/deployment.txt) | The database and API started with zero tasks. |
| [Persistence](kubernetes/persistence.txt) | POST created ID 1. The same ID and text survived both Pod replacements. |
| [Health](operations/health.txt) | PostgreSQL and the API each reported one task. |
| [Frontend update](operations/frontend.txt) | Follow-up rollout and check of the task hint served through Ingress. |

The backend rollout was followed by two temporary HTTP 503 responses. The API recovered before the PostgreSQL restart. The claim UID remained `b00b1919-8052-4703-9399-4b212948500c` throughout verification.

The initial rollout reused the 2.6 frontend image with the 2.8 version label. The frontend update corrects the old storage hint. Only IDs and text persist.

[Verification screenshot](../../screenshots/exercise-2.8-persistence.png) · [Sentinel screenshot](../../screenshots/exercise-2.8-sentinel.png) · [Guide](../../../the_project/README.md#exercise-28--the-project-step-11)
