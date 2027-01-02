"""Exercise 2.8. Run from the repository root. Pause todo writes during migration."""
import argparse
import json
import os
import secrets
import subprocess
import time
from pathlib import Path

K = ["kubectl", "--context", "k3d-dwk", "-n", "project"]
DB = "statefulset/todo-postgres"
APP = "deployment/todo-backend"
PVC = "pvc/data-todo-postgres-0"
IMAGE = "todo-backend:2.8"
ROOT = "the_project/todo_backend"
URL = "http://sentinel.localhost:8081/todos"


def require(ok, reason):
    if not ok:
        raise SystemExit("STOP: " + reason)


def run(*args, **kw):
    return subprocess.run(args, check=True, text=True, **kw)


def read(*args):
    return run(*K, *args, stdout=subprocess.PIPE).stdout.strip()


def wait(resource):
    run(*K, "rollout", "status", resource, "--timeout=180s")


def http(payload=None):
    args = ["curl", "--noproxy", "*", "--resolve", "sentinel.localhost:8081:127.0.0.1",
            "--max-time", "10", "-fsS", "-w", "\\n%{http_code}", URL]
    if payload is not None:
        args += ["-H", "Content-Type: application/json", "-d", json.dumps(payload)]
    body, code = run(*args, stdout=subprocess.PIPE).stdout.rsplit("\n", 1)
    require(code == ("200" if payload is None else "201"), "Unexpected status " + code)
    return json.loads(body)


def sql(statement):
    return run(*K, "exec", "-i", "todo-postgres-0", "--", "psql", "-XAtq",
               "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d", "todos",
               input=statement + "\n", stdout=subprocess.PIPE).stdout.strip()


def rows():
    return json.loads(sql("SELECT coalesce(json_agg(t ORDER BY id),'[]') FROM public.todos t;"))


def check(expected):
    require(rows() == expected, "SQL data differs from expected list")
    for _ in range(20):
        try:
            require(http() == expected, "API data differs from SQL")
            print(f"PASS: SQL and GET /todos match all {len(expected)} items by ID and text")
            return
        except subprocess.CalledProcessError:
            time.sleep(1)
    raise SystemExit("STOP: Ingress unavailable")


def migrate(old):
    require(isinstance(old, list) and all(isinstance(x, dict) and
            type(x.get("id")) is int and x["id"] > 0 and isinstance(x.get("text"), str)
            for x in old), "Unexpected API format")
    current = rows()
    if current == old:
        return
    require(not current, "Existing PostgreSQL data differs. No overwrite.")
    folder = Path.home() / ".local/state/dwk/backups"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    backup = folder / ("todos-2.8-" + secrets.token_hex(6) + ".json")
    data = json.dumps(old, ensure_ascii=False)
    with os.fdopen(os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w",
                   encoding="utf-8") as out:
        out.write(data)
    print("Private backup outside the repository:", backup.name)
    sql(f"""BEGIN;
LOCK TABLE public.todos IN ACCESS EXCLUSIVE MODE;
INSERT INTO public.todos (id,text)
SELECT id,text FROM json_to_recordset(
 convert_from(decode('{data.encode().hex()}','hex'),'UTF8')::json
) AS item(id bigint,text text);
SELECT setval(pg_get_serial_sequence('public.todos','id'),max(id)) FROM public.todos;
COMMIT;""")
    require(rows() == old, "Import mismatch. Original backend still active.")


def deploy():
    prior = read("get", APP, "-o", "jsonpath={.spec.template.spec.containers[0].image}")
    require(prior in ("todo-backend:2.6", IMAGE), "Unexpected backend image " + prior)
    run(*K, "get", "storageclass", "local-path")
    files = [ROOT + "/database/", ROOT + "/manifests/deployment.yaml",
             "the_project/manifests/deployment.yaml"]
    for path in files:
        run(*K, "apply", "--dry-run=server", "-f", path)
    run("docker", "build", "-t", IMAGE, ROOT)
    run("docker", "build", "-t", "todo-app:2.8", "the_project")
    run("k3d", "image", "import", IMAGE, "todo-app:2.8", "-c", "dwk")
    if not read("get", "secret/todo-db-auth", "--ignore-not-found", "-o", "name"):
        require(not read("get", PVC, "--ignore-not-found", "-o", "name"),
                "Restore original Secret for existing claim")
        secret = {"apiVersion": "v1", "kind": "Secret",
                  "metadata": {"name": "todo-db-auth", "namespace": "project"},
                  "stringData": {k: secrets.token_hex(32) for k in ("admin", "app")}}
        run(*K, "create", "-f", "-", input=json.dumps(secret))
    run(*K, "apply", "-f", files[0])
    wait(DB)
    run(*K, "get", DB, PVC, "svc/todo-postgres")
    if prior != IMAGE:
        expected = http()
        migrate(expected)
        require(http() == expected, "Tasks changed during import. Pause writes and reconcile.")
    else:
        expected = rows()
    run(*K, "apply", "-f", files[1])
    wait(APP)
    check(expected)
    run(*K, "apply", "-f", files[2])
    wait("deployment/todo-app")
    print("PASS: Sentinel deployment complete")


def ids():
    pods = json.loads(read("get", "pods", "-l", "app=todo-backend", "-o", "json"))
    active = [x for x in pods["items"] if not x["metadata"].get("deletionTimestamp")]
    require(len(active) == 1 and active[0]["spec"]["containers"][0]["image"] == IMAGE,
            "Expected one active 2.8 backend")
    result = [active[0]["metadata"]["uid"]]
    for obj in ("pod/todo-postgres-0", PVC):
        result.append(read("get", obj, "-o", "jsonpath={.metadata.uid}"))
    require(all(result), "Missing UID")
    print("Backend, PostgreSQL, PVC UIDs:", *result)
    return result


def verify():
    wait(DB)
    wait(APP)
    before = ids()
    original = http()
    check(original)
    text = "Verify PostgreSQL persistence " + secrets.token_hex(3)
    created = http({"text": text})
    require(created["text"] == text and type(created["id"]) is int, "Invalid response")
    print("POST /todos HTTP 201 | ID", created["id"])
    expected = original + [created]
    check(expected)
    for target in (APP, DB):
        run(*K, "rollout", "restart", target)
        wait(target)
        check(expected)
    after = ids()
    require(before[0] != after[0] and before[1] != after[1] and before[2] == after[2],
            "Unexpected Pod or PVC identity")
    print("PASS: Todos survived both Pod replacements with the same PVC.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["deploy", "verify"])
    args = parser.parse_args()
    try:
        (deploy if args.action == "deploy" else verify)()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"STOP: {exc}") from None
