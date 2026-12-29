"""Real HTTP requests over loopback. No cluster, shared counter or fixed ports."""
import importlib.util
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
RECORD = b"2026-12-27T20:39:09.406Z: 6f2851c5-7736-4090-9078-4ad1e9e742e8"


def load(name, source):
    spec = importlib.util.spec_from_file_location(name, ROOT / source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ping = load("ping", "ping_pong/main.py")
reader = load("reader", "log_output/reader/main.py")


def get(server, path):
    connection = HTTPConnection(*server.server_address, timeout=5)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


class CounterTests(unittest.TestCase):
    def start(self, server):
        thread = Thread(target=server.serve_forever, args=(0.03,), daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        return server

    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("MESSAGE", None)
        os.environ.pop("INFORMATION_FILE", None)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        reader.LOG_FILE = Path(directory.name) / "output.log"
        reader.LOG_FILE.write_bytes(RECORD + b"\n")
        self.pong = self.start(ping.PingPongServer(("127.0.0.1", 0)))
        reader.PING_PONG_URL = f"http://127.0.0.1:{self.pong.server_port}/pings"
        self.log = self.start(ThreadingHTTPServer(("127.0.0.1", 0), reader.LogReaderHandler))

    def test_read_only(self):
        self.assertEqual(get(self.pong, "/pings"), (200, b"0"))
        for i in range(3):
            self.assertEqual(get(self.pong, "/pingpong"), (200, f"pong {i}".encode()))
        for _ in range(2):
            self.assertEqual(get(self.log, "/"), (200, RECORD + b".\nPing / Pongs: 3\n"))
            self.assertEqual(get(self.pong, "/pings"), (200, b"3"))

    def test_file_refresh_and_message(self):
        path = reader.LOG_FILE.with_name("information.txt")
        os.environ.update(INFORMATION_FILE=str(path), MESSAGE="Hola, México")
        self.assertEqual(get(self.log, "/")[0], 503)
        for text in ("first", "updated"):
            path.write_text(text + "\n", encoding="utf-8")
            prefix = f"file content: {text}\nenv variable: MESSAGE=Hola, México\n".encode()
            self.assertEqual(get(self.log, "/"), (200, prefix + RECORD + b".\nPing / Pongs: 0\n"))
        self.assertEqual(get(self.pong, "/pings"), (200, b"0"))

    def test_missing_message(self):
        os.environ["INFORMATION_FILE"] = str(reader.LOG_FILE)
        self.assertEqual(get(self.log, "/")[0], 503)

    def test_parallel(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(lambda _: get(self.pong, "/pingpong"), range(20)))
        self.assertCountEqual(replies, [(200, f"pong {i}".encode()) for i in range(20)])
        self.assertEqual(get(self.pong, "/pings"), (200, b"20"))

    def test_unknown_routes(self):
        self.assertEqual(get(self.pong, "/unknown")[0], 404)
        self.assertEqual(get(self.log, "/pings")[0], 404)
        self.assertEqual(get(self.pong, "/pings"), (200, b"0"))

    def test_writer_startup(self):
        reader.LOG_FILE.unlink()
        self.assertEqual(get(self.log, "/")[0], 503)
        reader.LOG_FILE.write_bytes(RECORD + b"\npartial")
        self.assertEqual(get(self.log, "/"), (200, RECORD + b".\nPing / Pongs: 0\n"))

    def test_bad_response(self):
        for status, body in [(200, b"abc"), (200, b"9" * 128), (500, b"2")]:
            with patch.object(ping.PingPongHandler, "do_GET",
                              lambda handler: reader.LogReaderHandler.send_text(handler, status, body)):
                self.assertEqual(get(self.log, "/")[0], 503)

    def test_timeout_and_recovery(self):
        with patch.object(reader, "HTTPConnection", side_effect=TimeoutError):
            self.assertEqual(get(self.log, "/")[0], 503)
        self.assertEqual(get(self.log, "/")[0], 200)

    def test_unavailable(self):
        self.pong.shutdown()
        self.pong.server_close()
        self.assertEqual(get(self.log, "/")[0], 503)


if __name__ == "__main__":
    unittest.main(verbosity=2)
