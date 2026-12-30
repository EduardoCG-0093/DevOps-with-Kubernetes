"""On-demand JPEG cache for Sentinel. All workers share a local Linux volume."""

import fcntl
import logging
import os
import re
import tempfile
import time
from dataclasses import dataclass
from http.client import HTTPException
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from PIL import Image

SIZE = int(os.environ["IMAGE_SIZE"])
MAX_BYTES = int(os.environ["IMAGE_MAX_BYTES"])
RETRY_SECONDS = int(os.environ["IMAGE_RETRY_SECONDS"])
if min(SIZE, MAX_BYTES, RETRY_SECONDS) < 1:
    raise ValueError("Image size, byte limit and retry interval must be positive")
URL = os.environ["IMAGE_SOURCE_URL"].rstrip("/") + f"/{SIZE}"
USER_AGENT = os.environ["IMAGE_USER_AGENT"]
logger = logging.getLogger(__name__)


class ImageUnavailable(RuntimeError):
    """No usable snapshot is available. The HTTP handler can return 503."""


@dataclass(frozen=True)
class Snapshot:
    data: bytes
    image_id: str
    saved_at: float
    ttl: int
    status: str

    @property
    def expires_at(self):
        return self.saved_at + self.ttl


def validate(data):
    if not data or len(data) > MAX_BYTES or not data.endswith(b"\xff\xd9"):
        raise ValueError("Empty, oversized or incomplete JPEG")
    try:
        with Image.open(BytesIO(data), formats=["JPEG"]) as image:
            if image.size != (SIZE, SIZE):
                raise ValueError(f"Expected a {SIZE} x {SIZE} image")
            image.load()
    except (OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise ValueError("Invalid JPEG") from error


def download(timeout):
    request = Request(f"{URL}?random={uuid4().hex}",
                      headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200 or response.headers.get_content_type() != "image/jpeg":
            raise ValueError("Unexpected Picsum response")
        data = response.read(MAX_BYTES + 1)
        image_id = response.headers.get("Picsum-ID", "")
        if not re.fullmatch(r"[0-9]{1,16}", image_id):
            image_id = "unknown"
        return image_id, data


class ImageCache:
    def __init__(self, directory=None, ttl=None, timeout=None):
        self.directory = Path(directory or os.environ["IMAGE_CACHE_DIR"])
        self.ttl = int(os.environ["IMAGE_CACHE_TTL"] if ttl is None else ttl)
        self.timeout = int(os.environ["IMAGE_TIMEOUT"] if timeout is None else timeout)
        if self.ttl <= 0 or self.timeout <= 0:
            raise ValueError("TTL and timeout must be positive")

    def get(self):
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            with (self.directory / ".snapshot.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                return self._get_locked()
        except OSError as error:
            raise ImageUnavailable("Image cache storage unavailable") from error

    def _current(self):
        # A crash between atomic publication and cleanup can leave two files.
        paths = sorted(self.directory.glob("snapshot-*.jpg"),
                       key=lambda p: p.stat().st_mtime_ns, reverse=True)
        for path in paths:
            match = re.fullmatch(r"snapshot-([0-9]{1,16}|unknown)\.jpg", path.name)
            if not match:
                continue
            with path.open("rb") as stream:
                data = stream.read(MAX_BYTES + 1)
            try:
                validate(data)
            except ValueError:
                continue
            return Snapshot(data, match[1], path.stat().st_mtime, self.ttl, "HIT")
        return None

    def _save(self, image_id, data):
        target = self.directory / f"snapshot-{image_id}.jpg"
        with tempfile.NamedTemporaryFile(dir=self.directory, prefix=".snapshot-",
                                         suffix=".tmp", delete=False) as tmp:
            temp = Path(tmp.name)
            try:
                tmp.write(data)
                tmp.flush()
                os.fsync(tmp.fileno())
                os.replace(temp, target)
            finally:
                temp.unlink(missing_ok=True)
        for path in self.directory.glob("snapshot-*.jpg"):
            if path != target and re.fullmatch(r"snapshot-(?:[0-9]{1,16}|unknown)\.jpg", path.name):
                path.unlink(missing_ok=True)
        return target.stat().st_mtime

    def _get_locked(self):
        old = self._current()
        now = time.time()
        if old and 0 <= now - old.saved_at < self.ttl:
            return old

        retry = self.directory / ".snapshot-failed"
        if not retry.exists() or not 0 <= now - retry.stat().st_mtime < RETRY_SECONDS:
            try:
                for _ in range(2):
                    image_id, data = download(self.timeout)
                    validate(data)
                    if not old or data != old.data:
                        break
                else:
                    raise ValueError("Picsum repeated the same image twice")
            except (OSError, HTTPException, ValueError) as error:
                logger.warning("Snapshot download failed: %s", error)
                retry.touch()
            else:
                saved = self._save(image_id, data)
                retry.unlink(missing_ok=True)
                return Snapshot(data, image_id, saved, self.ttl, "REFRESH" if old else "MISS")

        if old:
            return Snapshot(old.data, old.image_id, old.saved_at, self.ttl, "STALE")
        raise ImageUnavailable("No snapshot available yet")
