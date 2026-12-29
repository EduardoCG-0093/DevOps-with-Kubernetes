"""Exercise 2.5 — serve configuration, the latest Writer record and Ping Pong count."""

import os
import re
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

LOG_FILE = Path(os.getenv("LOG_FILE", "/data/output.log"))
PING_PONG_URL = os.getenv("PING_PONG_URL", "http://ping-pong-svc/pings")
RECORD = re.compile(
    rb"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z: "
    rb"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"
)


def configuration_prefix():
    # Older local clients can still run the Reader without a ConfigMap.
    path = os.getenv("INFORMATION_FILE")
    message = os.getenv("MESSAGE")
    if path is None and message is None:
        return b""
    if not path or message is None:
        raise ValueError("Incomplete Reader configuration")
    content = Path(path).read_text(encoding="utf-8").rstrip("\n")
    return f"file content: {content}\nenv variable: MESSAGE={message}\n".encode()


def latest_record():
    # Writer appends 63-byte lines. Ignore a final write still in progress.
    with LOG_FILE.open("rb") as stream:
        end = stream.seek(0, os.SEEK_END)
        start = max(0, end - 4096)
        stream.seek(start)
        tail = stream.read(end - start)
    complete, newline, _ = tail.rpartition(b"\n")
    if not newline:
        return None
    record = complete.rpartition(b"\n")[2]
    if not RECORD.fullmatch(record):
        raise ValueError("Invalid Writer record")
    return record


def read_counter():
    url = urlsplit(PING_PONG_URL)
    if url.scheme != "http" or not url.hostname or url.path != "/pings":
        raise ValueError("Expected an HTTP URL ending in /pings")
    conn = HTTPConnection(url.hostname, url.port, timeout=2)
    try:
        conn.request("GET", url.path)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Ping Pong returned HTTP {response.status}")
        raw = response.read(128)
        if response.length not in (None, 0):
            raise ValueError("Incomplete or oversized response")
    finally:
        conn.close()
    count = raw.removesuffix(b"\n")
    if len(raw) == 128 or not count.isdigit():
        raise ValueError("Invalid counter")
    return count


class LogReaderHandler(BaseHTTPRequestHandler):
    def send_text(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlsplit(self.path).path != "/":
            self.send_error(404)
            return
        try:
            record = latest_record()
            if record is None:
                self.send_text(503, b"Waiting for log records.\n")
                return
        except FileNotFoundError:
            self.send_text(503, b"Waiting for log records.\n")
            return
        except (OSError, ValueError) as error:
            self.log_error("Log record unavailable: %s", error)
            self.send_text(503, b"Log record unavailable.\n")
            return
        try:
            prefix = configuration_prefix()
        except (OSError, ValueError) as error:
            self.log_error("Configuration unavailable: %s", error)
            self.send_text(503, b"Configuration unavailable.\n")
            return
        try:
            count = read_counter()
        except (OSError, HTTPException, ValueError) as error:
            self.log_error("Ping Pong unavailable: %s", str(error) or type(error).__name__)
            self.send_text(503, b"Ping Pong unavailable.\n")
            return
        self.send_text(200, prefix + record + b".\nPing / Pongs: " + count + b"\n")


def main():
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8080"))
    with ThreadingHTTPServer((host, port), LogReaderHandler) as server:
        print(f"Log Reader listening on {host}:{server.server_port}", flush=True)
        print(f"Reading {LOG_FILE} and {PING_PONG_URL}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
