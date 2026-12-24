"""Run from the repo root on Linux. Uses temporary files and local HTTP ports."""
import os
import subprocess
import sys
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from select import select
from tempfile import TemporaryDirectory


@contextmanager
def server(script, log, counter):
    env = dict(os.environ, HOST="127.0.0.1", PORT="0", LOG_FILE=str(log),
               COUNTER_FILE=str(counter))
    with subprocess.Popen([sys.executable, script], env=env,
                          stdout=subprocess.PIPE, text=True) as proc:
        try:
            if not select([proc.stdout], [], [], 10)[0]:
                raise TimeoutError(script)
            line = proc.stdout.readline()
            if "listening on" not in line:
                raise RuntimeError(f"Check server logs for {script}")
            yield int(line.rsplit(":", 1)[1])
        finally:
            proc.terminate()
            proc.wait(timeout=5)


def get(port, path="/"):
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def check(ok, label):
    if not ok:
        raise SystemExit(f"FAIL: {label}")
    print(f"PASS: {label}")


with TemporaryDirectory(prefix="dwk-111-") as directory:
    log = Path(directory) / "output.log"
    counter = Path(directory) / "counter.txt"
    record = b"2026-12-24T00:00:05.000Z: 8523ecb1-c716-4cb6-a044-b9e83bb98e43"
    with server("log_output/reader/main.py", log, counter) as reader:
        check(get(reader)[0] == 503, "Missing log returns 503")
        log.write_bytes(record.replace(b"05.000", b"00.000") + b"\n")
        check(get(reader)[0] == 503 and not counter.exists(), "Missing counter stays absent")
        with server("ping_pong/main.py", log, counter) as ping:
            check(get(reader)[1].endswith(b"Ping / Pongs: 0\n"), "Initial count is zero")
            for i in range(3):
                check(get(ping, "/pingpong") == (200, f"pong {i}".encode()), f"pong {i}")
            with log.open("ab") as stream:
                stream.write(record + b"\npartial")
            expected = (200, record + b".\nPing / Pongs: 3\n")
            check(get(reader) == expected, "Latest complete record and count 3")
            check(get(reader) == expected and counter.read_bytes() == b"3\n",
                  "Repeated GET / does not increment the counter")
            check(get(reader, "/unknown")[0] == 404, "Unknown route returns 404")
        with server("ping_pong/main.py", log, counter) as ping:
            check(get(ping, "/pingpong") == (200, b"pong 3") and
                  get(reader)[1].endswith(b"Ping / Pongs: 4\n"), "Ping Pong restart preserves count")
        counter.write_bytes(b"invalid\n")
        check(get(reader)[0] == 503 and counter.read_bytes() == b"invalid\n",
              "Invalid counter returns 503 without modification")
