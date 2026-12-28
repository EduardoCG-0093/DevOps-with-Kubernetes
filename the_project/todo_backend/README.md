# Todo Backend

## Exercise 2.2 — In-memory task API

The Flask API owns a list protected by a lock. Gunicorn runs one worker with four threads in a single replica. Workers would otherwise have independent task lists. A process restart resets the data and ID sequence.

| Operation | Result |
|---|---|
| GET /todos | 200 and a JSON array |
| POST /todos with a valid text field | 201 and the new object with id and text |
| Empty, whitespace-only or oversized text | 400 |
| Unsupported media type | 415 |
| Request body above 4096 bytes | 413 |

The API checks the 140 UTF-16 code unit limit before trimming the text. This matches the browser's maxlength convention.

### Run from the repository root

```bash
uv run --project the_project python -B the_project/todo_backend/tests/test_todos.py
PORT=9095 uv run --project the_project python -B the_project/todo_backend/main.py
```

In another terminal, create a local task and fetch the list.

```bash
curl -i -H 'Content-Type: application/json' -d '{"text":"Check service routing"}' http://127.0.0.1:9095/todos
curl -i http://127.0.0.1:9095/todos
```

In Kubernetes, todo-backend-svc listens on port 80 and targets port 8080. The frontend's local development proxy is unnecessary there. Traefik routes browser requests directly to the backend Service.

[Deployment and browser test](../README.md#exercise-22--the-project-step-8) · [API tests](../../docs/evidence/exercise-2.2/application/backend-tests.txt) · [Request log](../../docs/evidence/exercise-2.2/kubernetes/backend-browser-requests.txt)

![Browser requests to the task API](../../docs/screenshots/exercise-2.2-browser-network.png)
