"""Exercise 1.11 — persistent Ping Pong counter on a shared Linux volume."""

import fcntl
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

COUNTER_FILE = Path(os.getenv("COUNTER_FILE", "/shared/counter.txt"))
LOCK_FILE = COUNTER_FILE.with_name(COUNTER_FILE.name + ".lock")


def read_count():
    raw = COUNTER_FILE.read_bytes().removesuffix(b"\n")
    if not raw.isdigit():
        raise ValueError("Invalid counter file")
    return int(raw)


def save_count(value):
    # Keep the temporary file on the same filesystem for atomic replacement.
    with NamedTemporaryFile(dir=COUNTER_FILE.parent, prefix=".counter-",
                            delete=False) as temp:
        path = Path(temp.name)
        try:
            temp.write(f"{value}\n".encode("ascii"))
            temp.flush()
            os.fchmod(temp.fileno(), 0o640)
            os.fsync(temp.fileno())
            os.replace(path, COUNTER_FILE)
        finally:
            path.unlink(missing_ok=True)


def update_count(*, initialize=False):
    # Each request opens its own descriptor. The lock survives counter replacement.
    with LOCK_FILE.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            current = read_count()
        except FileNotFoundError:
            if not initialize:
                raise
            save_count(0)
            return 0
        if not initialize:
            save_count(current + 1)
        return current


class PingPongHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path != "/pingpong":
            self.send_error(404)
            return
        try:
            current = update_count()
        except (OSError, ValueError) as error:
            self.log_error("Counter unavailable: %s", error)
            self.send_error(503, "Counter unavailable")
            return

        body = f"pong {current}".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8080"))
    count = update_count(initialize=True)
    with ThreadingHTTPServer((host, port), PingPongHandler) as server:
        print(f"Ping Pong listening on {host}:{server.server_port}", flush=True)
        print(f"Counter file: {COUNTER_FILE} (requests: {count})", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
