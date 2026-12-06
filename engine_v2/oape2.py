"""Continuous scheduler with thread-local HTTP/1.1 connections."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import hashlib
import ctypes
import http.client as http
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from urllib.parse import urlsplit
from contextlib import contextmanager
import socket
import ssl

class RetryableHTTP(ConnectionError):
    def __init__(self, status, retry_after=None):
        super().__init__(f'Transient HTTP status {status}')
        self.delay = min(30, int(retry_after)) if retry_after and retry_after.isdecimal() else 0

@contextmanager
def probe_available(url, interfaces):
    errors = []
    for interface in interfaces:
        with __import__('contextlib').ExitStack() as stack:
            try:
                response = stack.enter_context(bound_probe(url, interface))
                if response.status in (408,429,500,502,503,504):
                    raise RetryableHTTP(response.status)
            except (OSError, http.HTTPException) as exc:
                errors.append(f'{interface.name}: {exc}')
                continue
            yield response
            return
    raise ConnectionError('No selected adapter could probe: ' + '; '.join(errors))

@contextmanager
def bound_probe(url, interface):
    u=urlsplit(url)
    if u.scheme not in ('http','https'): raise ValueError('Invalid scheme')
    conn=(http.HTTPSConnection if u.scheme=='https' else http.HTTPConnection)(u.hostname,u.port,timeout=30)
    conn._create_connection=interface.connect
    try:
        conn.request('GET',(u.path or '/')+('?' + u.query if u.query else ''),headers={'Range':'bytes=0-0','Accept-Encoding':'identity'})
        with conn.getresponse() as response:
            response.geturl=lambda: url
            yield response
    finally: conn.close()
from engine_v2.parallel import request, validate

def available_memory():
    if os.name != "nt":
        return 256*1024*1024
    class Memory(ctypes.Structure):
        _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(name,ctypes.c_ulonglong) for name in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
    m=Memory()
    m.length=ctypes.sizeof(m)
    return int(m.available) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) else 256*1024*1024

def buffer_limit(workers, available):
    return max(65536,min(4194304,available//max(1,workers)//32))

def download(url,destination,expected_sha256=None,workers=16,max_workers=16,
             buffer=262144,chunk=2*1024*1024,retries=3, adaptive=True, on_sample=None, interfaces=(), cancel=None, pause=None):
    if not 1<=workers<=max_workers<=32 or not 65536<=buffer<=4194304 or chunk<65536 or not 0<=retries<=10:
        raise ValueError("Invalid configuration")
    interfaces=tuple(interfaces)
    if len({i.index for i in interfaces})!=len(interfaces): raise ValueError('Duplicate interface')
    if len(interfaces)>workers: raise ValueError('More interfaces than workers')
    def checkpoint():
        while pause is not None and pause.is_set():
            if cancel is not None and cancel.is_set(): raise InterruptedError('Cancelled')
            time.sleep(.1)
        if cancel is not None and cancel.is_set(): raise InterruptedError('Cancelled')
    checkpoint()
    started=time.monotonic()
    with (probe_available(url,interfaces) if interfaces else request(url,0,0)) as r:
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
    counters={}
    counter_lock=threading.Lock()
    def transferred():
        with counter_lock:
            return sum(counters.values())
    live_buffer=min(buffer,buffer_limit(max_workers,available_memory()))
    adapter_bytes={i.name:0 for i in interfaces}
    def connection(interface):
        if not hasattr(local,'pool'): local.pool={}
        if interface not in local.pool:
            cls=http.HTTPSConnection if u.scheme=="https" else http.HTTPConnection
            conn=cls(u.hostname,u.port,timeout=30)
            if interface is not None: conn._create_connection=interface.connect
            local.pool[interface]=conn
            with lock: connections.append(conn)
        return local.pool[interface]
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        path=Path(d)/"partial"
        path.touch()
        def transfer(a,b,interface):
            for attempt in range(retries+1):
                checkpoint()
                conn=connection(interface)
                try:
                    headers={"Range":f"bytes={a}-{b}","Accept-Encoding":"identity"}
                    if etag: headers["If-Match"]=etag
                    conn.request("GET",(u.path or "/")+("?" + u.query if u.query else ""),headers=headers)
                    with conn.getresponse() as r:
                        if r.status in (408,429,500,502,503,504): raise RetryableHTTP(r.status,r.headers.get('Retry-After'))
                        validate(r,a,b,total,etag)
                        with path.open("r+b",buffering=0) as out:
                            out.seek(a)
                            remaining=b-a+1
                            while remaining:
                                checkpoint()
                                data=r.read(min(live_buffer,remaining))
                                if not data: raise http.IncompleteRead(b"",remaining)
                                view=memoryview(data)
                                while view:
                                    n=out.write(view)
                                    if not n: raise IOError("Short write")
                                    view=view[n:]
                                remaining-=len(data)
                                with counter_lock:
                                    counters[a]=max(counters.get(a,0),b-a+1-remaining)
                                    if interface is not None: adapter_bytes[interface.name]+=len(data)
                            if r.read(1): raise IOError("Oversized range")
                    return b-a+1
                except (ConnectionError,TimeoutError,http.IncompleteRead,http.RemoteDisconnected,http.CannotSendRequest,http.ResponseNotReady,socket.gaierror,ssl.SSLEOFError) as exc:
                    conn.close()
                    if attempt==retries: raise ConnectionError(f'{interface.name if interface else "Default route"}: range {a}-{b}: {exc}') from exc
                    time.sleep(max(getattr(exc,'delay',0),min(5,.25*2**attempt)))
                except BaseException:
                    conn.close()
                    raise
        try:
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                pending=set()
                assigned={}
                active={i:0 for i in interfaces or (None,)}
                window=time.monotonic()
                last=0
                previous=None
                trial=False
                previous_workers=workers
                cooldown=0
                while cursor<total or pending:
                    checkpoint()
                    while cursor<total and len(pending)<workers:
                        # Keep enough ranges available for the tail.
                        size=min(chunk,max(65536,(total-cursor+workers-1)//workers))
                        end=min(total,cursor+size)
                        interface=min(active,key=active.get)
                        f=pool.submit(transfer,cursor,end-1,interface)
                        pending.add(f)
                        assigned[f]=interface
                        active[interface]+=1
                        cursor=end
                    finished,pending=wait(pending,timeout=max(0.01,2-(time.monotonic()-window)),return_when=FIRST_COMPLETED)
                    for f in finished:
                        active[assigned.pop(f)]-=1
                        done+=f.result()
                    elapsed=time.monotonic()-window
                    if elapsed>=2:
                        current=transferred()
                        speed=(current-last)/elapsed
                        history.append((workers,chunk,speed,live_buffer))
                        if on_sample:
                            on_sample(dict(total=total,bytes=current,bytes_per_second=speed,workers=workers,buffer=live_buffer,available_ram=available_memory(),adapter_bytes=dict(adapter_bytes)))
                        if adaptive and cursor<total and trial:
                            if speed<previous*1.05: workers=previous_workers
                            trial=False
                            cooldown=2
                        elif adaptive and cooldown:
                            cooldown-=1
                        elif adaptive and workers<max_workers and total-cursor>=chunk*workers*2 and speed>0:
                            previous=speed
                            previous_workers=workers
                            workers=min(max_workers,workers*2)
                            trial=True
                        desired=max(65536,min(4194304,int(speed/max(workers,1)/8)))
                        if adaptive:
                            live_buffer=min(buffer_limit(max_workers,available_memory()),desired)
                            chunk=min(8*1024*1024,max(chunk,int(speed/max(workers,1))))
                        window=time.monotonic()
                        last=current
        finally:
            for conn in connections: conn.close()
        with path.open("r+b") as out:
            if done!=total or os.fstat(out.fileno()).st_size!=total: raise IOError("Incomplete output")
            digest=hashlib.file_digest(out,"sha256").hexdigest()
            if expected_sha256 and digest!=expected_sha256.lower(): raise IOError("SHA-256 mismatch")
            os.fsync(out.fileno())
        checkpoint()
        os.replace(path,target)
    return {"bytes":total,"seconds":time.monotonic()-started,"sha256":digest,"history":history,"adapter_bytes":adapter_bytes}
