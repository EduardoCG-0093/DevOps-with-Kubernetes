"""Local Linux integration test. Run from the DWK repository root."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from select import select
from tempfile import TemporaryDirectory


@contextmanager
def server(file):
    env = dict(os.environ, HOST="127.0.0.1", PORT="0", COUNTER_FILE=str(file))
    with subprocess.Popen([sys.executable, "ping_pong/main.py"], env=env,
                          stdout=subprocess.PIPE, text=True) as proc:
        try:
            if not select([proc.stdout], [], [], 10)[0]:
                raise TimeoutError("Server startup timed out")
            port = int(proc.stdout.readline().strip().split(":")[-1])
            yield port
        finally:
            proc.terminate()
            proc.wait(timeout=5)


def get(port, path="/pingpong"):
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def check(condition, description):
    if not condition:
        raise SystemExit("FAIL: " + description)
    print("PASS:", description)


with TemporaryDirectory(prefix="dwk-111-") as directory:
    file = Path(directory) / "counter.txt"
    with server(file) as port:
        check(file.read_text() == "0\n", "Initial file contains 0")
        check(get(port, "/unknown")[0] == 404 and file.read_text() == "0\n",
              "Unknown path does not increment the counter")
        check([get(port) for _ in range(3)] == [(200, b"pong 0"), (200, b"pong 1"), (200, b"pong 2")]
              and file.read_text() == "3\n", "Three GETs return pong 0..2 and store 3")
    with server(file) as first, server(file) as second:
        check(get(first, "/pingpong?id=4") == (200, b"pong 3"), "Restart preserves count")
        with ThreadPoolExecutor(max_workers=5) as pool:
            results = list(pool.map(get, [first, second] * 50))
        check(sorted(results) == sorted((200, f"pong {i}".encode()) for i in range(4,104))
              and file.read_text() == "104\n", "100 concurrent requests across two processes, final count 104")
        file.write_text("invalid\n")
        check(get(first)[0] == 503 and file.read_text() == "invalid\n",
              "Corrupt data returns 503 without resetting the counter")
