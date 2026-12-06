"""Single-stream reference downloader for v2 benchmarks."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

def download(url, destination, buffer_size=256*1024, expected_sha256=None):
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("HTTP or HTTPS required")
    if not 4096 <= buffer_size <= 16*1024*1024:
        raise ValueError("Invalid buffer size")
    destination = Path(destination)
    digest = hashlib.sha256()
    count = 0
    start = time.monotonic()
    temporary = None
    try:
        with urlopen(Request(url, headers={"Accept-Encoding": "identity"}), timeout=30) as response:
            if response.status != 200 or response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("Unexpected HTTP response")
            length = response.headers.get("Content-Length")
            with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as output:
                temporary = output.name
                while True:
                    block = response.read(buffer_size)
                    if not block:
                        break
                    output.write(block)
                    digest.update(block)
                    count += len(block)
                if length is not None and count != int(length):
                    raise IOError("Incomplete response")
                if expected_sha256 and digest.hexdigest() != expected_sha256.lower():
                    raise IOError("SHA-256 mismatch")
                output.flush()
                os.fsync(output.fileno())
        os.replace(temporary, destination)
        temporary = None
        return {"bytes": count, "seconds": time.monotonic()-start, "sha256": digest.hexdigest()}
    finally:
        if temporary is not None:
            os.unlink(temporary)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("destination")
    parser.add_argument("--buffer", type=int, default=256*1024)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    result = download(args.url, args.destination, args.buffer, args.sha256)
    print(result)
    print(f"{result['bytes']/max(result['seconds'], 1e-9)/1e6:.2f} MB/s")
