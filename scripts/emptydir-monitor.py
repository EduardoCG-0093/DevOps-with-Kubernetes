#!/usr/bin/env python3
"""Read-only sampling for exercise 1.10. All times are UTC observation times."""
import argparse
import csv
import json
import re
import shutil
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path

K = ["kubectl", "--context", "k3d-dwk", "-n", "default", "--request-timeout=4s"]
LINE = re.compile(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z: ([a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})")
SELECTORS = {"pods": "app=log-output",
             "endpointslices": "kubernetes.io/service-name=log-output-svc"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def snapshot(kind):
    result = subprocess.run(K + ["get", kind, "-l", SELECTORS[kind], "-o", "json"],
                            capture_output=True, timeout=7, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-300:] or "kubectl failed")
    rows = []
    for item in json.loads(result.stdout)["items"]:
        meta = item["metadata"]
        if kind == "pods":
            status = item.get("status", {})
            rows.append(dict(name=meta["name"], uid=meta["uid"],
                             deleting=bool(meta.get("deletionTimestamp")),
                             node=item["spec"].get("nodeName"), ip=status.get("podIP"),
                             phase=status.get("phase"),
                             ready=any(c["type"] == "Ready" and c["status"] == "True"
                                       for c in status.get("conditions", [])),
                             containers={c["name"]: [c.get("ready"), c.get("restartCount"),
                                                       c.get("containerID")]
                                         for c in status.get("containerStatuses", [])}))
        else:
            for ep in item.get("endpoints", []):
                ref = ep.get("targetRef", {})
                rows.append(dict(slice=meta["name"], pod=ref.get("name"), uid=ref.get("uid"),
                                 ip=ep["addresses"], **{k: ep.get("conditions", {}).get(k)
                                 for k in ("ready", "serving", "terminating")}))
    return sorted(rows, key=lambda row: str(row.get("uid")))


def http():
    conn = HTTPConnection("127.0.0.1", 8081, timeout=2)
    try:
        conn.request("GET", "/")
        response = conn.getresponse()
        if response.status != 200:
            return response.status, "", "", ""
        ids = {}
        count = 0
        for line in response:
            match = LINE.fullmatch(line.rstrip(b"\r\n"))
            if not match:
                return 200, "", "", "unexpected body"
            ids[match[1].decode()] = None
            count += 1
        return 200, count, "|".join(ids), "" if count else "empty body"
    finally:
        conn.close()


def monitor(folder, seconds):
    stop = threading.Event()
    deadline = time.monotonic() + seconds

    def sample(kind):
        previous = None
        ok = errors = 0
        is_http = kind == "http"
        filename = "http.csv" if is_http else kind + ".jsonl"
        with (folder / filename).open("x", encoding="utf-8", newline="") as stream:
            if is_http:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(["start_utc", "end_utc", "status", "latency_ms", "records", "uuids", "error"])
            while not stop.is_set() and time.monotonic() < deadline:
                start, stamp = time.monotonic(), now()
                error = ""
                try:
                    if is_http:
                        status, count, ids, error = http()
                    else:
                        data = snapshot(kind)
                except Exception as exc:
                    error = str(exc).replace("\n", " ")[:300] or type(exc).__name__
                    status, count, ids, data = "transport", "", "", None
                end = now()
                if is_http:
                    ms = round((time.monotonic() - start) * 1000, 3)
                    writer.writerow([stamp, end, status, ms, count, ids, error])
                    key = (status, ids, error)
                    message = f"{status} records={count} {ids}"
                    ok += int(status == 200 and not error)
                else:
                    stream.write(json.dumps(dict(start_utc=stamp, end_utc=end,
                                                 items=data, error=error)) + "\n")
                    key = (data, error)
                    message = str([(r.get("name") or r.get("pod"), r["ready"])
                                   for r in data or []])
                    ok += int(bool(data) and any(r["ready"] for r in data))
                stream.flush()
                errors += int(bool(error))
                if key != previous:
                    print(end, kind, message, error, flush=True)
                    previous = key
                stop.wait(max(0, (0.25 if is_http else 0.5) - (time.monotonic() - start)))
        return ok, errors

    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = {kind: pool.submit(sample, kind) for kind in (*SELECTORS, "http")}
        try:
            for task in tasks.values():
                task.result()
        finally:
            stop.set()
    with (folder / "http.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    print("HTTP", dict(Counter(r["status"] for r in rows)))
    print("Full observations:", folder)
    if any(not task.result()[0] or task.result()[1] for task in tasks.values()):
        raise SystemExit("Incomplete data or sampling errors. Inspect the files.")
    print("Sampling complete. Check UID and UUID transitions separately.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New directory only")
    parser.add_argument("--seconds", type=int, default=120)
    args = parser.parse_args()
    if args.seconds < 1 or not shutil.which("kubectl"):
        parser.error("Use positive seconds and install kubectl.")
    try:
        args.output.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("Output already exists. Choose a new directory.")
    try:
        monitor(args.output, args.seconds)
    except KeyboardInterrupt:
        print(f"\nMonitoring interrupted. Partial samples preserved in {args.output}")
        raise SystemExit(130) from None
