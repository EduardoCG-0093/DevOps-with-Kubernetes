"""Exercise 2.7 — PostgreSQL counter with a loopback-only test mode."""

import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import urlsplit


class PingPongServer(ThreadingHTTPServer):
    def __init__(self, address):
        self.local = address[0] == "127.0.0.1" and "PGHOST" not in os.environ
        if self.local:
            self.count = 0
            self.lock = Lock()
        else:
            import psycopg
            self.db = psycopg
            for key in ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD"):
                if not os.environ.get(key):
                    raise RuntimeError(f"Missing {key}")
        super().__init__(address, PingPongHandler)

    def counter(self, increment):
        if self.local:  # Existing offline HTTP tests bind to loopback.
            with self.lock:
                old = self.count
                self.count += int(increment)
                return old
        sql = ("UPDATE public.counter SET value = value + 1 WHERE id = 1 RETURNING value - 1"
               if increment else "SELECT value FROM public.counter WHERE id = 1")
        try:
            with self.db.connect(connect_timeout=3, options="-c statement_timeout=3000") as conn:
                row = conn.execute(sql).fetchone()
                return row[0] if row else None
        except self.db.Error as exc:
            print(f"Counter unavailable ({type(exc).__name__})", flush=True)
            return None


class PingPongHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path not in ("/pingpong", "/pings"):
            self.send_error(404)
            return

        current = self.server.counter(path == "/pingpong")
        if current is None:
            self.send_error(503, "Counter unavailable")
            return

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
