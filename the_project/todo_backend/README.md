# Todo Backend

[Current PostgreSQL setup](#exercise-28--postgresql-storage) · [Deployment guide](../README.md#exercise-28--the-project-step-11)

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

## Exercise 2.4 — Backend in project

The [Deployment](manifests/deployment.yaml) and [Service](manifests/service.yaml) use `project`. Traefik forwards the browser's `/todos` requests to `todo-backend-svc:80` in that namespace. A client in another namespace can use `todo-backend-svc.project`.

After [deploying Step 9](../README.md#exercise-24--the-project-step-9), check the short Service name from the frontend Pod. This read-only probe prints the list size.

```bash
kubectl --context k3d-dwk -n project exec deployment/todo-app -- python -c '
import json
from http.client import HTTPConnection
c = HTTPConnection("todo-backend-svc", 80, timeout=5)
c.request("GET", "/todos")
r = c.getresponse()
tasks = json.loads(r.read())
if r.status != 200 or not isinstance(tasks, list):
    raise SystemExit("Invalid API response")
print(len(tasks))
c.close()
'
```

Both instances started empty. Three tasks created through the browser reached only the new backend. The test compared their text and IDs before the old backend was removed. This was a routing test with fresh data. Existing in-memory tasks would require a separate transfer.

![Backend comparison before cleanup](../../docs/screenshots/exercise-2.4-backend-independence.png)

[Request log](../../docs/evidence/exercise-2.4/networking/backend-browser-requests.txt) · [Final HTTP check](../../docs/evidence/exercise-2.4/networking/final-http-validation.txt)

## Exercise 2.6 — Runtime configuration

The [Deployment](manifests/deployment.yaml) imports [todo-settings](../manifests/configmap.yaml). Gunicorn binds to `HOST` and `PORT` at startup. The Deployment sets `GUNICORN_WORKERS=1` and `GUNICORN_THREADS=4`. Keep one worker and one replica while tasks live in process memory.

Flask registers GET and POST at `TODO_PATH`. The API limits request bodies to `MAX_CONTENT_LENGTH` bytes and validates task text in UTF-16 code units against `TODO_MAX_LENGTH`. An oversized body returns 413. An invalid text length returns 400.

```bash
uv run --project the_project --locked python -B the_project/todo_backend/tests/test_todos.py
kubectl --context k3d-dwk -n project exec deployment/todo-backend -- printenv TODO_PATH TODO_MAX_LENGTH PORT
```

The [local boundary test](../../docs/evidence/exercise-2.6/application/dynamic-character-limit.txt) verified that only the two valid submissions were added. The proxy and backend returned the same five tasks. Kubernetes used a separate in-memory list.

![Local task length checks](../../docs/screenshots/exercise-2.6-dynamic-character-limit.png)

[Run both services](../README.md#exercise-26--the-project-step-10) · [Backend tests](../../docs/evidence/exercise-2.6/application/backend-tests.txt) · [All evidence](../../docs/evidence/exercise-2.6/)

## Exercise 2.8 — PostgreSQL storage

The backend uses Psycopg with parameterized inserts. PostgreSQL generates the ID and returns it with the stored text. Reads order rows by ID. The application role can read tasks and insert text. It receives only the application password from the Secret.

The readiness probe calls `GET /ready`, which queries the table even when it is empty. Database errors return HTTP 503. In Kubernetes the backend requires PostgreSQL. Standalone offline tests retain the in-memory mode.

```bash
kubectl --context k3d-dwk -n project exec todo-postgres-0 -- psql -U postgres -d todos -c 'SELECT count(*) FROM public.todos'
```

[Database resources](database/postgres.yaml) · [Persistence evidence](../../docs/evidence/exercise-2.8/kubernetes/persistence.txt)
