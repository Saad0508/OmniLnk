"""Continuous scheduler with thread-local HTTP/1.1 connections."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import hashlib
import http.client as http
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from urllib.parse import urlsplit
from engine_v2.parallel import request, validate

def download(url,destination,expected_sha256=None,workers=8,max_workers=16,
             buffer=262144,chunk=2*1024*1024,retries=3):
    if not 1<=workers<=max_workers<=32 or not 65536<=buffer<=4194304 or chunk<65536 or not 0<=retries<=10:
        raise ValueError("Invalid configuration")
    started=time.monotonic()
    with request(url,0,0) as r:
        m=re.fullmatch(r"bytes 0-0/([1-9][0-9]*)",r.headers.get("Content-Range",""))
        if not m: raise IOError("Ranges unsupported")
        total=int(m[1])
        etag=r.headers.get("ETag")
        if not etag or not re.fullmatch(r'"[^"]*"',etag): etag=None
        if not etag and not expected_sha256: raise IOError("Validator required")
        validate(r,0,0,total,etag)
        if len(r.read(2))!=1: raise IOError("Invalid probe")
        u=urlsplit(r.geturl())
    if u.scheme not in ("http","https"): raise ValueError("Invalid scheme")
    local=threading.local()
    connections=[]
    lock=threading.Lock()
    target=Path(destination)
    cursor=done=0
    history=[]
    def connection():
        if getattr(local,"conn",None) is None:
            cls=http.HTTPSConnection if u.scheme=="https" else http.HTTPConnection
            local.conn=cls(u.hostname,u.port,timeout=30)
            with lock: connections.append(local.conn)
        return local.conn
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        path=Path(d)/"partial"
        path.touch()
        def transfer(a,b):
            for attempt in range(retries+1):
                conn=connection()
                try:
                    headers={"Range":f"bytes={a}-{b}","Accept-Encoding":"identity"}
                    if etag: headers["If-Match"]=etag
                    conn.request("GET",(u.path or "/")+("?" + u.query if u.query else ""),headers=headers)
                    with conn.getresponse() as r:
                        if r.status in (408,429,500,502,503,504): raise ConnectionError("Transient HTTP status")
                        validate(r,a,b,total,etag)
                        with path.open("r+b",buffering=0) as out:
                            out.seek(a)
                            remaining=b-a+1
                            while remaining:
                                data=r.read(min(buffer,remaining))
                                if not data: raise http.IncompleteRead(b"",remaining)
                                view=memoryview(data)
                                while view:
                                    n=out.write(view)
                                    if not n: raise IOError("Short write")
                                    view=view[n:]
                                remaining-=len(data)
                            if r.read(1): raise IOError("Oversized range")
                    return b-a+1
                except (ConnectionError,TimeoutError,http.IncompleteRead,http.RemoteDisconnected,http.CannotSendRequest,http.ResponseNotReady):
                    conn.close()
                    if attempt==retries: raise
                    time.sleep(min(5,.25*2**attempt))
                except BaseException:
                    conn.close()
                    raise
        try:
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                pending=set()
                window=time.monotonic()
                last=0
                previous=None
                trial=False
                while cursor<total or pending:
                    while cursor<total and len(pending)<workers:
                        # Keep enough ranges available for the tail.
                        size=min(chunk,max(65536,(total-cursor+workers-1)//workers))
                        end=min(total,cursor+size)
                        pending.add(pool.submit(transfer,cursor,end-1))
                        cursor=end
                    finished,pending=wait(pending,return_when=FIRST_COMPLETED)
                    for f in finished: done+=f.result()
                    elapsed=time.monotonic()-window
                    if elapsed>=1 and cursor<total:
                        speed=(done-last)/elapsed
                        history.append((workers,chunk,speed))
                        if trial:
                            if speed<previous*1.05: workers=max(1,workers//2)
                            trial=False
                        elif workers<max_workers and total-cursor>=chunk*workers*2 and speed>0:
                            previous=speed
                            workers=min(max_workers,workers*2)
                            trial=True
                        chunk=min(8*1024*1024,max(chunk,int(speed/max(workers,1))))
                        window=time.monotonic()
                        last=done
        finally:
            for conn in connections: conn.close()
        with path.open("r+b") as out:
            if done!=total or os.fstat(out.fileno()).st_size!=total: raise IOError("Incomplete output")
            digest=hashlib.file_digest(out,"sha256").hexdigest()
            if expected_sha256 and digest!=expected_sha256.lower(): raise IOError("SHA-256 mismatch")
            os.fsync(out.fileno())
        os.replace(path,target)
    return {"bytes":total,"seconds":time.monotonic()-started,"sha256":digest,"history":history}
