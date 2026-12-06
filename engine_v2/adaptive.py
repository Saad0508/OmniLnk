"""Adaptive range batches; configuration changes never discard completed ranges."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.client import IncompleteRead, RemoteDisconnected
from urllib.error import HTTPError, URLError
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import urlsplit
from engine_v2.parallel import request, validate
from engine_v2.oape import Policy

def download(url, destination, expected_sha256=None, policy=None,
             chunk_size=1024*1024, on_batch=None, retries=3, retry_delay=0.25):
    if urlsplit(url).scheme not in ("http","https") or chunk_size < 65536:
        raise ValueError("Invalid URL or chunk size")
    if not 0 <= retries <= 10 or retry_delay < 0:
        raise ValueError('Invalid retry settings')
    policy = policy if policy is not None else Policy()
    started = time.monotonic()
    with request(url,0,0) as response:
        match = re.fullmatch(r"bytes 0-0/([1-9][0-9]*)",response.headers.get("Content-Range",""))
        if not match:
            raise IOError("Ranges unsupported")
        total = int(match[1])
        etag = response.headers.get("ETag")
        if not etag or not re.fullmatch(r'"[^"]*"',etag):
            etag = None
        if not etag and not expected_sha256:
            raise IOError("Strong ETag or expected SHA-256 required")
        validate(response,0,0,total,etag)
        if len(response.read(2)) != 1:
            raise IOError("Invalid probe")
        url = response.geturl()
    destination = Path(destination)
    cursor = 0
    history = []
    attempted = set()
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        path = Path(directory)/"partial"
        path.touch()
        def transfer_once(first,last,buffer):
            with request(url,first,last,etag) as response, path.open("r+b",buffering=0) as output:
                validate(response,first,last,total,etag)
                output.seek(first)
                remaining = last-first+1
                while remaining:
                    block = response.read(min(buffer,remaining))
                    if not block:
                        raise IncompleteRead(b"", remaining)
                    view = memoryview(block)
                    while view:
                        n = output.write(view)
                        if not n:
                            raise IOError("Short write")
                        view = view[n:]
                    remaining -= len(block)
                if response.read(1):
                    raise IOError("Oversized range")
        def transfer(first,last,buffer):
            for attempt in range(retries+1):
                try:
                    return transfer_once(first,last,buffer)
                except HTTPError as exc:
                    code = exc.code
                    exc.close()
                    if code not in (408,429,500,502,503,504) or attempt == retries:
                        raise
                except (URLError, IncompleteRead, RemoteDisconnected, TimeoutError, ConnectionError):
                    if attempt == retries:
                        raise
                time.sleep(min(5,retry_delay*2**attempt))
        with ThreadPoolExecutor(max_workers=policy.max_workers) as pool:
            def batch(config, amount):
                nonlocal cursor
                if not policy.allowed(config):
                    raise ValueError("Invalid configuration")
                amount = min(amount,total-cursor)
                if not amount:
                    return None
                begin = cursor
                count = min(config.workers,amount)
                ranges = [(begin+amount*i//count,begin+amount*(i+1)//count-1) for i in range(count)]
                start = time.monotonic()
                futures = [pool.submit(transfer,a,b,config.buffer) for a,b in ranges]
                for f in futures:
                    f.result()
                speed = amount/max(time.monotonic()-start,1e-9)
                cursor += amount
                event = {"bytes":cursor,"workers":config.workers,"buffer":config.buffer,"bytes_per_second":speed}
                history.append(event)
                if on_batch:
                    on_batch(dict(event))
                return speed
            while cursor < total:
                best = policy.best
                candidates = [c for c in policy.candidates() if (best,c) not in attempted]
                # Try scaling up, then buffer tuning, then scaling down.
                candidates.sort(key=lambda c: 0 if c.workers > best.workers else 1 if c.workers == best.workers else 2)
                trial = candidates[0] if candidates else None
                amount = chunk_size*max(best.workers,trial.workers if trial else best.workers)
                if trial and total-cursor >= 6*amount:
                    refs, trials = [], []
                    for _ in range(3):
                        refs.append(batch(best,amount))
                        trials.append(batch(trial,amount))
                    attempted.add((best,trial))
                    policy.observe(trial,refs,trials)
                else:
                    batch(best,min(chunk_size*best.workers,total-cursor))
        with path.open("r+b") as output:
            if cursor != total or os.fstat(output.fileno()).st_size != total:
                raise IOError("Incomplete output")
            digest = hashlib.file_digest(output,"sha256").hexdigest()
            if expected_sha256 and digest != expected_sha256.lower():
                raise IOError("SHA-256 mismatch")
            os.fsync(output.fileno())
        os.replace(path,destination)
    return {"bytes":total,"seconds":time.monotonic()-started,"sha256":digest,
            "configuration":policy.best,"history":history}
