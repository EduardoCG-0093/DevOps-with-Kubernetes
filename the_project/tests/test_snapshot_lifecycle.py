"""Exercise 1.12. Real Flask routes and filesystem, simulated Picsum."""
import hashlib
import json
import os
import subprocess
import sys
import time
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

TTL = 15


def worker(photo):
    from PIL import Image
    from the_project import app

    def fixture(timeout):
        if photo == "offline":
            raise TimeoutError("simulated outage")
        buffer = BytesIO()
        Image.new("RGB", (1200, 1200), (int(photo), 80, 110)).save(buffer, "JPEG")
        return photo, buffer.getvalue()

    app.testing = True
    with patch("the_project.image_cache.download", side_effect=fixture) as download:
        with app.test_client() as client:
            home = client.get("/")
            response = client.get("/image")
            h = response.headers
            print(json.dumps(dict(
                home=home.status_code, status=response.status_code,
                kind=response.mimetype, state=h.get("X-Image-Cache"),
                saved=h.get("X-Saved-At"), remaining=int(h.get("X-Remaining-Ms", 0)),
                retry=h.get("Retry-After"), calls=download.call_count,
                digest=hashlib.sha256(response.data).hexdigest(),
            )))


class Lifecycle(unittest.TestCase):
    def request(self, directory, photo, expected, calls):
        env = dict(os.environ, IMAGE_CACHE_DIR=str(directory), IMAGE_CACHE_TTL=str(TTL),
                   IMAGE_TIMEOUT="10", ACCESS_METHOD="local", EXERCISE_VERSION="1.12")
        run = subprocess.run([sys.executable, __file__, "--worker", photo],
                             env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        print(f"GET /image {result['status']} {result['state'] or 'UNAVAILABLE'} "
              f"downloads={result['calls']} sha256={result['digest']}", flush=True)
        self.assertEqual(result["home"], 200)
        self.assertEqual(result["calls"], calls)
        self.assertEqual(result["state"], expected)
        if expected is None:
            self.assertEqual(result["status"], 503)
            self.assertEqual(result["retry"], "30")
        else:
            self.assertEqual(result["status"], 200)
            self.assertEqual(result["kind"], "image/jpeg")
            self.assertTrue(result["saved"])
        return result

    def test_lifecycle(self):
        print("Flask test client | simulated Picsum | fresh process per request | TTL 15s")
        with TemporaryDirectory(prefix="dwk-112-", dir="/tmp") as root:
            cache = Path(root) / "images"
            first = self.request(cache, "10", "MISS", 1)
            time.sleep(1)
            hit = self.request(cache, "offline", "HIT", 0)
            self.assertEqual(hit["digest"], first["digest"])
            self.assertEqual(hit["saved"], first["saved"])
            self.assertTrue(0 < hit["remaining"] < first["remaining"] <= TTL * 1000)
            print("PASS restart preserved image and expiry. Waiting for TTL...", flush=True)
            time.sleep(max(0, float(first["saved"]) + TTL + 0.2 - time.time()))
            fresh = self.request(cache, "110", "REFRESH", 1)
            self.assertNotEqual(fresh["digest"], first["digest"])
            self.assertGreaterEqual(float(fresh["saved"]) - float(first["saved"]), TTL)

            # Accelerate the second expiry and later the retry window on test files only.
            old = time.time() - TTL - 1
            os.utime(cache / "snapshot-110.jpg", (old, old))
            stale = self.request(cache, "offline", "STALE", 1)
            paused = self.request(cache, "220", "STALE", 0)
            for result in (stale, paused):
                self.assertEqual(result["digest"], fresh["digest"])
                self.assertEqual(result["remaining"], 0)
            old = time.time() - 31
            os.utime(cache / ".snapshot-failed", (old, old))
            recovered = self.request(cache, "220", "REFRESH", 1)
            self.assertNotEqual(recovered["digest"], fresh["digest"])
            self.request(Path(root) / "empty", "offline", None, 1)
            print("PASS expiry, fallback, retry, recovery and offline startup")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(sys.argv[2])
    else:
        unittest.main()
