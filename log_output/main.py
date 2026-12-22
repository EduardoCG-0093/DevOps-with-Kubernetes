import os
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

INSTANCE_ID = str(uuid.uuid4())


def current_status():
    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    return f"{timestamp.replace('+00:00', 'Z')}: {INSTANCE_ID}"


def write_logs():
    while True:
        print(current_status(), flush=True)
        time.sleep(5)


class StatusHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path != "/":
            self.send_error(404)
            return

        body = (current_status() + "\n").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8080"))
    with ThreadingHTTPServer((host, port), StatusHandler) as server:
        Thread(target=write_logs, daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
