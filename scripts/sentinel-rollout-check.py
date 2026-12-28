"""Exercise 2.2. Compare the 1.13 to 2.2 rollout. GET /image can renew expired images."""
import argparse
import hashlib
import http.client
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

directory = Path("docs/evidence/exercise-2.2/kubernetes")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("phase", choices=["before", "after"])
phase = parser.parse_args().phase
before = directory / "snapshot-before.json"
after = directory / "snapshot-after.json"


def resource(*args):
    return json.loads(subprocess.check_output([
        "kubectl", "--context", "k3d-dwk", "-n", "default", "get", *args, "-o", "json"
    ]))


def pod(name, version):
    pods = [p for p in resource("pods", "-l", "app="+name)["items"]
            if not p["metadata"].get("deletionTimestamp")]
    if len(pods) != 1:
        sys.exit("Expected one active Pod for "+name)
    p = pods[0]
    c = p["status"]["containerStatuses"][0]
    if not c["ready"] or p["spec"]["containers"][0]["image"] != name+":"+version:
        sys.exit("Check readiness and image version for "+name)
    return dict(uid=p["metadata"]["uid"], image=name+":"+version,
                container=c["containerID"], restarts=c["restartCount"])


def get(path):
    conn = http.client.HTTPConnection("127.0.0.1", 8081, timeout=25)
    try:
        conn.request("GET", path, headers={"Host":"sentinel.localhost:8081"})
        response = conn.getresponse()
        body = response.read()
        if response.status != 200:
            sys.exit(f"{path} HTTP {response.status}")
        return response.headers, body
    finally:
        conn.close()


if phase == "before" and (before.exists() or after.exists()):
    sys.exit("Existing snapshot evidence. Review it before starting another run.")
if phase == "after":
    if after.exists():
        sys.exit(f"Existing result at {after}. No files changed.")
    if not before.is_file():
        sys.exit(f"Missing {before}. No comparison possible. Keep any terminal evidence.")
    try:
        old = json.loads(before.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        sys.exit(f"Cannot read {before}: {exc}")
    if (not isinstance(old, dict) or not isinstance(old.get("frontend"), dict)
            or not old["frontend"].get("uid") or not isinstance(old.get("backend"), dict)
            or not all(old.get(k) for k in ("pvc", "volume", "sha256", "picsum", "saved"))):
        sys.exit(f"Incomplete baseline at {before}. Review before continuing.")
version = "1.13" if phase == "before" else "2.2"
front = pod("todo-app", version)
back = pod("todo-backend", "2.2")
claim = resource("pvc", "sentinel-images-pvc")
if claim["status"]["phase"] != "Bound":
    sys.exit("Image PVC is not Bound")
if ("EXERCISE "+version+"<").encode() not in get("/")[1]:
    sys.exit("Unexpected frontend version through Ingress")
todos = json.loads(get("/todos")[1])
if not isinstance(todos, list):
    sys.exit("Expected an array from /todos")
h, image = get("/image")
if h.get_content_type() != "image/jpeg" or not image.startswith(b"\xff\xd8"):
    sys.exit("Expected JPEG")
remaining = int(h.get("X-Remaining-Ms", "-1"))
data = dict(utc=datetime.now(timezone.utc).isoformat(), frontend=front, backend=back,
            pvc=claim["metadata"]["uid"], volume=claim["spec"]["volumeName"],
            todos=len(todos), cache=h.get("X-Image-Cache"), remaining_ms=remaining,
            picsum=h.get("X-Picsum-Id"), saved=h.get("X-Saved-At"),
            sha256=hashlib.sha256(image).hexdigest())
report = json.dumps(data, indent=2)+"\n"
print(report, end="")
if not data["picsum"] or not data["saved"] or remaining < 0:
    sys.exit("Missing cache metadata")
if phase == "before":
    if remaining < 180000 or data["cache"] not in ("HIT", "MISS", "REFRESH"):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        observation = directory / f"snapshot-deferred-{stamp}.json"
        with observation.open("x", encoding="utf-8") as f:
            f.write(report)
        sys.exit(f"Short TTL or stale image. Saved observation to {observation}. "
                 "Do not deploy yet. Retry before after cache expiry.")
    with before.open("x") as f:
        f.write(report)
    print("READY: start monitoring now")
else:
    with after.open("x") as f:
        f.write(report)
    checks = {
        "Frontend Pod replaced": front["uid"] != old["frontend"]["uid"],
        "Backend Pod and container unchanged": back == old["backend"],
        "Same claim and volume": all(data[k] == old[k] for k in ("pvc", "volume")),
        "Same JPEG and original save time": all(data[k] == old[k] for k in ("sha256", "picsum", "saved")),
        "Cache HIT": data["cache"] == "HIT",
    }
    for label, result in checks.items():
        print("PASS" if result else "REVIEW", label)
    if not all(checks.values()):
        sys.exit("Review results and TTL before attributing a change to the rollout.")
