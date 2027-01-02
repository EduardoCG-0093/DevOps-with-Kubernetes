"""Exercise 2.7. Run from the repository root with /pingpong traffic paused."""
import argparse
import json
import re
import secrets
import subprocess
import time

K = ["kubectl", "--context", "k3d-dwk", "-n", "exercises"]
DB = "statefulset/ping-postgres"
APP = "deployment/ping-pong"
PVC = "pvc/data-ping-postgres-0"
IMAGE = "ping-pong:2.7"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def read(*args):
    return run(*K, *args, stdout=subprocess.PIPE).stdout.strip()


def ensure(ok, message):
    if not ok:
        raise SystemExit("STOP: " + message)


def wait(resource):
    run(*K, "rollout", "status", resource, "--timeout=180s")


def sql(query):
    return read("exec", "ping-postgres-0", "--", "psql", "-XAtq", "-v",
                "ON_ERROR_STOP=1", "-U", "postgres", "-d", "pingpong", "-c", query)


def http(path):
    return run("curl", "--noproxy", "*", "-fsS", "--max-time", "8",
               "http://127.0.0.1:8081" + path, stdout=subprocess.PIPE).stdout.strip()


def counter():
    match = re.search(r"^Ping / Pongs: ([0-9]+)$", http("/"), re.M)
    ensure(match, "Unexpected Log Output response")
    return int(match[1])


def check(expected):
    ensure(sql("SELECT value FROM public.counter WHERE id=1") == str(expected),
           "Unexpected SQL value. Check for concurrent requests.")
    for _ in range(15):
        try:
            if counter() == expected:
                print(f"PASS: PostgreSQL and GET / agree on {expected}")
                return
        except subprocess.CalledProcessError:
            pass
        time.sleep(1)
    raise SystemExit("STOP: Log Output did not converge")


def deploy():
    run(*K, "get", "storageclass", "local-path")
    for path in ("ping_pong/database/", "ping_pong/manifests/"):
        run(*K, "apply", "--dry-run=server", "-f", path)
    prior = read("get", APP, "-o", "jsonpath={.spec.template.spec.containers[0].image}")
    ensure(prior in ("ping-pong:2.1", IMAGE), f"Unexpected existing image {prior}")
    run("docker", "build", "-t", IMAGE, "ping_pong")
    run("k3d", "image", "import", IMAGE, "-c", "dwk")
    if not read("get", "secret/ping-db-auth", "--ignore-not-found", "-o", "name"):
        ensure(not read("get", PVC, "--ignore-not-found", "-o", "name"),
               "Existing PVC. Restore its original Secret before continuing.")
        secret = {"apiVersion": "v1", "kind": "Secret",
                  "metadata": {"name": "ping-db-auth", "namespace": "exercises"},
                  "stringData": {key: secrets.token_hex(32) for key in ("admin", "app")}}
        run(*K, "create", "-f", "-", input=json.dumps(secret))
    run(*K, "apply", "-f", "ping_pong/database/")
    wait(DB)
    run(*K, "get", "svc/ping-postgres", DB, PVC)
    current = int(sql("SELECT value FROM public.counter WHERE id=1"))
    print("SQL counter before migration:", current)
    if prior != IMAGE:
        old = counter()
        print("Previous HTTP counter:", old)
        if old and not current:
            current = int(sql(f"UPDATE public.counter SET value={old} "
                              "WHERE id=1 AND value=0 RETURNING value"))
        ensure(current == old == counter(), "Counters differ. Check traffic before switching.")
    run(*K, "apply", "-f", "ping_pong/manifests/")
    wait(APP)
    check(current)


def identity():
    pods = json.loads(read("get", "pods", "-l", "app=ping-pong", "-o", "json"))["items"]
    active = [p for p in pods if not p["metadata"].get("deletionTimestamp")]
    ensure(len(active) == 1 and active[0]["spec"]["containers"][0]["image"] == IMAGE,
           "Expected one active Ping Pong 2.7 Pod")
    uid = lambda name: read("get", name, "-o", "jsonpath={.metadata.uid}")
    ids = (active[0]["metadata"]["uid"], uid("pod/ping-postgres-0"), uid(PVC))
    ensure(all(ids), "Missing UID")
    print("Ping Pong, PostgreSQL and PVC UIDs:", *ids)
    return ids


def verify():
    wait(APP)
    wait(DB)
    before = identity()
    n = counter()
    check(n)
    reply = http("/pingpong")
    print("GET /pingpong:", reply)
    ensure(reply == f"pong {n}", "Unexpected increment response")
    check(n + 1)
    for target in (APP, DB):
        run(*K, "rollout", "restart", target)
        wait(target)
        check(n + 1)
    after = identity()
    ensure(before[0] != after[0] and before[1] != after[1] and before[2] == after[2],
           "Unexpected Pod or PVC identity")
    print("PASS: Counter survived both Pod replacements with the same PVC.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["deploy", "verify"])
    args = parser.parse_args()
    try:
        (deploy if args.action == "deploy" else verify)()
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"STOP: {error}") from None
