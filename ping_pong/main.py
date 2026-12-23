"""Exercise 1.9 — one in-memory counter per Python process."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import urlsplit

counter = 0
counter_lock = Lock()


def next_count():
    global counter

    with counter_lock:
        current = counter
        counter += 1
        return current


class PingPongHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path != "/pingpong":
            self.send_error(404)
            return

        body = f"pong {next_count()}".encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8080"))

    with ThreadingHTTPServer((host, port), PingPongHandler) as server:
        print(f"Ping Pong listening on {host}:{port}", flush=True)

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
