"""Controlled HTTP response-delay and bandwidth benchmark (not physical routing)."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
from pathlib import Path
import tempfile
import threading
import statistics
import time
from engine_v2.baseline import download as baseline
from engine_v2.parallel import download

DATA = bytes(range(256))*32768
DIGEST = hashlib.sha256(DATA).hexdigest()

class Server(ThreadingHTTPServer):
    request_queue_size = 128
    def __init__(self, rate, delay, per_connection):
        super().__init__(("127.0.0.1", 0), Handler)
        self.rate = rate
        self.delay = delay
        self.per_connection = per_connection
        self.lock = threading.Lock()
        self.next_slot = 0.0

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        r = self.headers.get("Range")
        a,b = map(int,r[6:].split("-")) if r else (0,len(DATA)-1)
        time.sleep(self.server.delay)
        self.send_response(206 if r else 200)
        self.send_header("ETag", '"controlled"')
        self.send_header("Content-Length", str(b-a+1))
        if r:
            self.send_header("Content-Range", f"bytes {a}-{b}/{len(DATA)}")
        self.end_headers()
        deadline = time.monotonic()
        for offset in range(a,b+1,65536):
            block = memoryview(DATA)[offset:min(offset+65536,b+1)]
            duration = len(block)/self.server.rate
            if self.server.per_connection:
                deadline = max(deadline,time.monotonic())+duration
            else:
                with self.server.lock:
                    deadline = max(self.server.next_slot,time.monotonic())+duration
                    self.server.next_slot = deadline
            time.sleep(max(0,deadline-time.monotonic()))
            self.wfile.write(block)

def main():
    scenarios = [
        ("shared-50Mbps-40ms",50,0.040,False),
        ("shared-200Mbps-100ms",200,0.100,False),
        ("per-connection-20Mbps-80ms",20,0.080,True),
    ]
    for name,mbps,delay,per_connection in scenarios:
        server = Server(mbps*1e6/8,delay,per_connection)
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                target=Path(d)/"file"
                url=f"http://127.0.0.1:{server.server_port}"
                for workers in (0,1,2,4,8,16):
                    for buffer in (65536,262144,1048576,4194304):
                        samples=[]
                        for _ in range(3):
                            result=download(url,target,workers,buffer,DIGEST) if workers else baseline(url,target,buffer,DIGEST)
                            samples.append(result["bytes"]/result["seconds"]/1e6)
                        print(f"scenario={name} workers={workers or 'baseline'} buffer={buffer//1024} KiB median={statistics.median(samples):.3f} MB/s",flush=True)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
if __name__=="__main__":
    main()
