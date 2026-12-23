#!/usr/bin/env python3
"""Sample Sentinel through HTTP or summarize an existing CSV. Never changes Kubernetes."""
import argparse
import csv
import math
import re
import time
from collections import Counter
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

SENTINEL_URL = "http://sentinel.localhost:8081/"


def request_target(url):
    # Keep the Ingress host even when WSL cannot resolve *.localhost.
    if url == SENTINEL_URL:
        return Request("http://127.0.0.1:8081/", headers={"Host": "sentinel.localhost:8081"})
    return url


FIELDS = ["timestamp", "request", "http_status", "version", "latency_ms"]
VERSION = re.compile(r"\d+(?:\.\d+)+")
FOOTER = re.compile(r"\bEXERCISE\s+(\d+(?:\.\d+)+)\b")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def sample(client, url, timeout, number):
    stamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    start = time.monotonic()
    code, version = 0, "CONNECTION_ERROR"
    try:
        with client.open(request_target(url), timeout=timeout) as response:
            body = response.read(1_048_576).decode("utf-8", errors="replace")
            code = response.status
            match = FOOTER.search(body)
            if code != 200:
                version = "HTTP_ERROR"
            elif "<title>Sentinel | Todo App</title>" in body and match:
                version = match.group(1)
            else:
                version = "UNKNOWN"
    except HTTPError as exc:
        code, version = exc.code, "HTTP_ERROR"
        exc.close()
    except (OSError, HTTPException):
        pass
    ms = (time.monotonic() - start) * 1000
    return [stamp, number, code, version, f"{ms:.3f}"]


class Report:
    def __init__(self, args):
        self.args = args
        self.counts = Counter()
        self.codes = Counter()
        self.times = []
        self.last = None
        self.run = self.phase = self.total = 0

    def add(self, row):
        stamp, index, code, version, ms = row
        code, ms = int(code), float(ms)
        if not math.isfinite(ms) or ms < 0:
            raise ValueError("Invalid latency")
        self.total += 1
        self.codes[code] += 1
        self.counts[version] += 1
        valid = code == 200 and VERSION.fullmatch(version)
        if valid:
            self.times.append(ms)
        key = (code, version)
        if key != self.last:
            self.run = 0
            print(f"{stamp}  #{index}  status={code}  {version}  {ms:.3f} ms", flush=True)
        self.last = key
        self.run += 1
        seq = self.args.expect
        if (valid and self.phase < len(seq) and version == seq[self.phase]
                and self.run >= self.args.stable):
            self.phase += 1
            print(f"Phase {self.phase}/{len(seq)} confirmed: {version} at #{index}", flush=True)
            if self.phase < len(seq):
                print(f"Waiting for {seq[self.phase]} ...", flush=True)

    def summary(self):
        print(f"Samples: {self.total} | HTTP 200: {self.codes[200]} | "
              f"Other HTTP: {self.total-self.codes[200]-self.codes[0]} | Transport errors: {self.codes[0]}")
        print("Versions / outcomes:", dict(self.counts))
        if not self.total:
            return 2
        data = sorted(self.times)
        n = len(data)
        print(f"Recognized Sentinel samples: {n}/{self.total} ({100*n/self.total:.2f}%)")
        if data:
            print(f"Latency (ms): min={data[0]:.3f} mean={sum(data)/n:.3f} max={data[-1]:.3f}")
            print("Nearest rank:", " ".join(
                f"P{p}={data[math.ceil(n*p/100)-1]:.3f}" for p in (50, 95, 99)))
        if self.args.expect and self.phase < len(self.args.expect):
            print("INCOMPLETE sequence. Next expected:", self.args.expect[self.phase])
            return 2
        if self.args.expect:
            print("Expected sequence observed.")
        else:
            print("Descriptive summary only. No transition required.")
        return int(n != self.total)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path, help="New CSV, never overwritten")
    mode.add_argument("--analyze", type=Path, help="Read a CSV without contacting the app")
    parser.add_argument("--url", default=SENTINEL_URL)
    parser.add_argument("--samples", type=int, default=600, help="Maximum number of requests")
    parser.add_argument("--interval", type=float, default=0.5, help="Seconds between requests")
    parser.add_argument("--timeout", type=float, default=2)
    parser.add_argument("--expect", nargs="+", default=[], help="Ordered UI labels, e.g. 1.8 1.5 1.8")
    parser.add_argument("--stable", type=int, default=5, help="Consecutive matches per phase")
    args = parser.parse_args()
    if any(not math.isfinite(v) or v <= 0 for v in (args.interval, args.timeout)) or min(args.samples, args.stable) < 1:
        parser.error("Use positive values for samples, stable, interval and timeout")
    if any(not VERSION.fullmatch(v) for v in args.expect):
        parser.error("Use dotted version labels")
    if any(a == b for a, b in zip(args.expect, args.expect[1:])):
        parser.error("Adjacent phases must be different")
    report = Report(args)
    try:
        if args.analyze:
            with args.analyze.open(encoding="utf-8-sig", newline="") as src:
                rows = csv.reader(src)
                if next(rows, None) != FIELDS:
                    parser.error("Unexpected CSV header")
                for row in rows:
                    report.add(row)
        else:
            if not args.url.startswith(("http://", "https://")):
                parser.error("Use an HTTP or HTTPS URL")
            client = build_opener(ProxyHandler({}), NoRedirect())
            with args.output.open("x", encoding="utf-8", newline="") as dst:
                writer = csv.writer(dst, lineterminator="\n")
                writer.writerow(FIELDS)
                print("Recording", args.url, "in", args.output, flush=True)
                try:
                    for number in range(1, args.samples + 1):
                        row = sample(client, args.url, args.timeout, number)
                        writer.writerow(row)
                        dst.flush()
                        report.add(row)
                        if args.expect and report.phase == len(args.expect):
                            break
                        if number < args.samples:
                            time.sleep(args.interval)
                except KeyboardInterrupt:
                    print("Stopped. Recorded samples kept.")
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    return report.summary()


if __name__ == "__main__":
    raise SystemExit(main())
