"""Validated range downloader; no physical adapter binding yet."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

def request(url, start, end, etag=None):
    headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
    if etag:
        headers["If-Match"] = etag
    return urlopen(Request(url, headers=headers), timeout=30)

def validate(response, start, end, total, etag):
    if response.status != 206 or response.headers.get("Content-Range") != f"bytes {start}-{end}/{total}":
        raise IOError("Invalid range response")
    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
        raise IOError("Unexpected encoding")
    if etag and response.headers.get("ETag") != etag:
        raise IOError("Resource changed")

def download(url, destination, workers=8, buffer_size=262144, expected_sha256=None):
    if urlsplit(url).scheme not in ("http", "https") or not 1 <= workers <= 64 or not 4096 <= buffer_size <= 16*1024*1024:
        raise ValueError("Invalid URL or configuration")
    start_time = time.monotonic()
    with request(url, 0, 0) as response:
        match = re.fullmatch(r"bytes 0-0/([1-9][0-9]*)", response.headers.get("Content-Range", ""))
        if not match:
            raise IOError("Server does not support validated ranges")
        total = int(match[1])
        etag = response.headers.get("ETag")
        if not etag or not re.fullmatch(r'"[^"]*"', etag):
            etag = None
        if not etag and not expected_sha256:
            raise IOError("Strong ETag or expected SHA-256 required")
        validate(response, 0, 0, total, etag)
        if len(response.read(2)) != 1:
            raise IOError("Invalid probe length")
        url = response.geturl()
    destination = Path(destination)
    workers = min(workers, total)
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        path = Path(directory)/"partial"
        with path.open("wb"):
            pass
        def transfer(index):
            first = total*index//workers
            last = total*(index+1)//workers-1
            with request(url, first, last, etag) as response, path.open("r+b", buffering=0) as output:
                validate(response, first, last, total, etag)
                output.seek(first)
                remaining = last-first+1
                while remaining:
                    block = response.read(min(buffer_size, remaining))
                    if not block:
                        raise IOError("Truncated range")
                    view = memoryview(block)
                    while view:
                        written = output.write(view)
                        if not written:
                            raise IOError("Short disk write")
                        view = view[written:]
                    remaining -= len(block)
                if response.read(1):
                    raise IOError("Oversized range")
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(transfer, range(workers)))
        with path.open("r+b") as output:
            if os.fstat(output.fileno()).st_size != total:
                raise IOError("Wrong output size")
            digest = hashlib.file_digest(output, "sha256").hexdigest()
            if expected_sha256 and digest != expected_sha256.lower():
                raise IOError("SHA-256 mismatch")
            os.fsync(output.fileno())
        os.replace(path, destination)
    return {"bytes": total, "seconds": time.monotonic()-start_time, "sha256": digest}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("destination")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--buffer", type=int, default=262144)
    p.add_argument("--sha256")
    a = p.parse_args()
    print(download(a.url, a.destination, a.workers, a.buffer, a.sha256))
