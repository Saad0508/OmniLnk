from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
from pathlib import Path
import tempfile
import threading
import unittest
from engine_v2.adaptive import download
from engine_v2.oape import Policy, Config

DATA = bytes(range(256))*16384+b"tail"
class Server(ThreadingHTTPServer):
    request_queue_size=128
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        a,b=map(int,self.headers["Range"][6:].split("-"))
        with self.server.lock:
            self.server.ranges.append((a,b))
        self.send_response(206)
        self.send_header("ETag",'"changed"' if self.path=="/changed" and b>a else '"stable"')
        self.send_header("Content-Range",f"bytes {a}-{b}/{len(DATA)}")
        self.send_header("Content-Length",str(b-a+1))
        self.end_headers()
        self.wfile.write(DATA[a:b+1])

class ForcedPolicy(Policy):
    def observe(self,config,reference_samples,trial_samples):
        # Deterministic integration test, independent of CI timing.
        return super().observe(config,[1]*3,[2]*3)

class AdaptiveTests(unittest.TestCase):
    def test_live_ranges_and_integrity(self):
        server=Server(("127.0.0.1",0),Handler)
        server.lock=threading.Lock()
        server.ranges=[]
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                target=Path(d)/"file"
                url=f"http://127.0.0.1:{server.server_port}"
                events=[]
                result=download(url,target,hashlib.sha256(DATA).hexdigest(),
                    policy=ForcedPolicy(max_workers=4),chunk_size=65536,on_batch=events.append)
                self.assertEqual(target.read_bytes(),DATA)
                self.assertEqual(result["bytes"],len(DATA))
                self.assertGreater(len({e["workers"] for e in events}),1)
                self.assertGreater(len({e["buffer"] for e in events}),1)
                cursor=0
                for a,b in sorted(server.ranges[1:]):
                    self.assertEqual(a,cursor)
                    cursor=b+1
                self.assertEqual(cursor,len(DATA))
                self.assertEqual(events[-1]["bytes"],len(DATA))
                for route,sha in (("/changed",None),("/","0"*64)):
                    with self.assertRaises(OSError):
                        download(url+route,target,sha,chunk_size=65536)
                    self.assertEqual(target.read_bytes(),DATA)
                    self.assertEqual(list(Path(d).iterdir()),[target])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
