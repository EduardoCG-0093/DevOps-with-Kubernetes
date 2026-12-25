"""Offline tests. Run from the_project with uv run python tests/test_image_cache.py."""

import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "the_project"))
import image_cache as cache


def jpeg(color, size=1200):
    output = BytesIO()
    Image.new("RGB", (size, size), color).save(output, "JPEG")
    return output.getvalue()


A, B = jpeg("blue"), jpeg("green")


class CacheTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = cache.ImageCache(self.root, ttl=600)
        mock = patch.object(cache, "download", return_value=("741", A))
        self.fetch = mock.start()
        self.addCleanup(mock.stop)
        self.path = self.root / "snapshot-741.jpg"

    def expire(self):
        self.store.get()
        os.utime(self.path, (1, 1))

    def test_default_ttl(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(cache.ImageCache().ttl, 600)

    def test_environment(self):
        with patch.dict(os.environ, IMAGE_CACHE_TTL="15", IMAGE_CACHE_DIR=str(self.root)):
            store = cache.ImageCache()
            self.assertEqual((store.ttl, store.directory), (15, self.root))

    def test_bad_settings(self):
        with self.assertRaises(ValueError):
            cache.ImageCache(ttl=0)

    def test_first_download(self):
        self.assertEqual(self.store.get().status, "MISS")
        self.assertEqual(self.path.read_bytes(), A)

    def test_before_and_at_expiry(self):
        first = self.store.get()
        self.fetch.return_value = ("1014", B)
        with patch.object(cache.time, "time", return_value=first.expires_at - 0.1):
            self.assertEqual(self.store.get().status, "HIT")
            self.fetch.assert_called_once()
        with patch.object(cache.time, "time", return_value=first.expires_at):
            new = self.store.get()
        self.assertEqual((new.status, new.data), ("REFRESH", B))
        self.assertEqual(len(list(self.root.glob("*.jpg"))), 1)

    def test_new_process(self):
        self.store.get()
        script = """
import sys
sys.path.insert(0, sys.argv[1])
import image_cache
def offline(timeout):
    raise AssertionError("Unexpected network request")
image_cache.download = offline
item = image_cache.ImageCache(sys.argv[2], ttl=600).get()
assert item.status == "HIT" and item.image_id == "741"
"""
        subprocess.run([sys.executable, "-c", script, str(Path(cache.__file__).parent),
                        str(self.root)], check=True)

    def test_concurrent_requests(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            items = list(pool.map(lambda _: self.store.get(), range(20)))
        self.fetch.assert_called_once()
        self.assertEqual(sum(i.status == "HIT" for i in items), 19)

    def test_stale_and_retry(self):
        self.expire()
        self.fetch.side_effect = TimeoutError()
        with self.assertLogs(cache.logger, "WARNING"):
            self.assertEqual(self.store.get().status, "STALE")
        self.assertEqual(self.store.get().data, A)
        self.assertEqual(self.fetch.call_count, 2)
        os.utime(self.root / ".snapshot-failed", (1, 1))
        self.fetch.side_effect = None
        self.fetch.return_value = ("1014", B)
        self.assertEqual(self.store.get().status, "REFRESH")

    def test_offline_without_image(self):
        self.fetch.side_effect = TimeoutError()
        with self.assertLogs(cache.logger, "WARNING"), self.assertRaises(cache.ImageUnavailable):
            self.store.get()
        with self.assertRaises(cache.ImageUnavailable):
            self.store.get()
        self.fetch.assert_called_once()

    def test_invalid_download_preserves_old(self):
        self.expire()
        self.fetch.return_value = ("1014", b"broken")
        with self.assertLogs(cache.logger, "WARNING"):
            self.assertEqual(self.store.get().status, "STALE")
        self.assertEqual(self.path.read_bytes(), A)

    def test_bad_jpegs(self):
        for data in (b"fake\xff\xd9", jpeg("red", 64), A[:-10], b"x" * (cache.MAX_BYTES+1)):
            with self.assertRaises(ValueError):
                cache.validate(data)

    def test_corruption(self):
        self.store.get()
        self.path.write_bytes(b"bad")
        self.assertEqual(self.store.get().data, A)
        self.assertEqual(self.fetch.call_count, 2)

    def test_duplicate_retry(self):
        self.expire()
        self.fetch.side_effect = [("741", A), ("1014", B)]
        self.assertEqual(self.store.get().data, B)

    def test_atomic_failure(self):
        self.expire()
        self.fetch.return_value = ("741", B)
        with patch.object(os, "replace", side_effect=OSError()), self.assertRaises(cache.ImageUnavailable):
            self.store.get()
        self.assertEqual(self.path.read_bytes(), A)
        self.assertFalse(list(self.root.glob("*.tmp")))

    def test_http_headers(self):
        with patch.object(cache, "urlopen") as opening:
            response = opening.return_value.__enter__.return_value
            response.status = 200
            response.headers = Message()
            response.headers["Content-Type"] = "image/jpeg"
            response.headers["Picsum-ID"] = "1014"
            response.read.return_value = B
            self.assertEqual(real_download(10), ("1014", B))
            response.headers.replace_header("Content-Type", "text/html")
            with self.assertRaises(ValueError):
                real_download(10)


real_download = cache.download

if __name__ == "__main__":
    unittest.main(verbosity=2)
