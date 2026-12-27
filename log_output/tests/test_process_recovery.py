"""Exercise 2.1: restart Ping Pong while the real Log Reader stays up."""
import os
import selectors
import subprocess
import sys
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = b"2026-12-27T20:39:09.406Z: 6f2851c5-7736-4090-9078-4ad1e9e742e8"


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=4)
    process.stdout.close()


class RecoveryTest(unittest.TestCase):
    def start(self, script, port=0, **settings):
        env = dict(os.environ, HOST="127.0.0.1", PORT=str(port), **settings)
        process = subprocess.Popen(
            [sys.executable, "-B", "-u", str(ROOT / script)],
            env=env, stdout=subprocess.PIPE, text=True,
        )
        self.addCleanup(stop, process)
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            self.assertTrue(selector.select(5), f"Startup timed out: {script}")
        line = process.stdout.readline().strip()
        self.assertIn("listening on 127.0.0.1:", line, f"Startup failed: {script}")
        print(f"PID {process.pid} | {line}", flush=True)
        return process, int(line.rsplit(":", 1)[1])

    def check(self, port, path, status, body):
        conn = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            data = response.read()
            print(f"GET :{port}{path} | HTTP {response.status} | {data.decode().strip()}", flush=True)
            self.assertEqual((response.status, data), (status, body))
        finally:
            conn.close()

    def test_restart(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        log = Path(temp.name) / "output.log"
        log.write_bytes(RECORD + b"\n")
        print("Local HTTP | fixed Writer record | independent processes", flush=True)
        pong, port = self.start("ping_pong/main.py")
        reader, output = self.start("log_output/reader/main.py", LOG_FILE=str(log),
                                    PING_PONG_URL=f"http://127.0.0.1:{port}/pings")
        self.check(port, "/pings", 200, b"0")
        for i in range(3):
            self.check(port, "/pingpong", 200, f"pong {i}".encode())
        for _ in range(2):
            self.check(output, "/", 200, RECORD + b".\nPing / Pongs: 3\n")
        self.check(port, "/pings", 200, b"3")
        stop(pong)
        self.check(output, "/", 503, b"Ping Pong unavailable.\n")
        self.start("ping_pong/main.py", port)
        self.check(port, "/pings", 200, b"0")
        self.check(output, "/", 200, RECORD + b".\nPing / Pongs: 0\n")
        self.check(port, "/pingpong", 200, b"pong 0")
        self.check(output, "/", 200, RECORD + b".\nPing / Pongs: 1\n")
        self.assertIsNone(reader.poll())
        print(f"PASS: Reader PID {reader.pid} survived 200 -> 503 -> 200", flush=True)


if __name__ == "__main__":
    unittest.main()
