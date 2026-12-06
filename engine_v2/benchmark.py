"""Local HTTP benchmark, including disk writes and SHA-256."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
from pathlib import Path
import tempfile
import threading
import statistics
from engine_v2.baseline import download as baseline
from engine_v2.parallel import download

DATA = bytes(range(256))*262144
class BenchmarkServer(ThreadingHTTPServer):
    request_queue_size = 128

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        r=self.headers.get("Range")
        a,b=map(int,r[6:].split("-")) if r else (0,len(DATA)-1)
        self.send_response(206 if r else 200)
        self.send_header("ETag", '"benchmark"')
        self.send_header("Content-Length",str(b-a+1))
        if r:
            self.send_header("Content-Range",f"bytes {a}-{b}/{len(DATA)}")
        self.end_headers()
        self.wfile.write(memoryview(DATA)[a:b+1])
def main():
    server=BenchmarkServer(("127.0.0.1",0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    digest=hashlib.sha256(DATA).hexdigest()
    try:
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"file"
            url=f"http://127.0.0.1:{server.server_port}"
            for workers in (0,1,2,4,8,16):
                for buffer in (65536,262144,1048576,4194304):
                    samples=[]
                    for _ in range(3):
                        result=download(url,target,workers,buffer,digest) if workers else baseline(url,target,buffer,digest)
                        samples.append(result["bytes"]/result["seconds"]/1e6)
                    print(f"workers={workers or 'baseline'} buffer={buffer//1024} KiB median={statistics.median(samples):.2f} MB/s",flush=True)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
if __name__=="__main__":
    main()
