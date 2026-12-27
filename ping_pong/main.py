"""Exercise 2.1 — one in-memory counter per Ping Pong process."""

import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import urlsplit


class PingPongServer(ThreadingHTTPServer):
    def __init__(self, address):
        self.count = 0
        self.lock = Lock()
        super().__init__(address, PingPongHandler)


class PingPongHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path not in ("/pingpong", "/pings"):
            self.send_error(404)
            return

        with self.server.lock:
            current = self.server.count
            if path == "/pingpong":
                self.server.count += 1

        body = (f"pong {current}" if path == "/pingpong" else str(current)).encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8080"))
    with PingPongServer((host, port)) as server:
        print(f"Ping Pong listening on {host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
