from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
from pathlib import Path
import tempfile
import threading
import unittest
from engine_v2.parallel import download

DATA = bytes(range(256))*4096+b"end"
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        a,b = map(int,self.headers["Range"][6:].split("-"))
        data = DATA[a:b+1]
        bad = b>a and self.path != "/ok"
        self.send_response(200 if bad and self.path=="/ignore" else 206)
        self.send_header("ETag", '"changed"' if bad and self.path=="/changed" else '"stable"')
        self.send_header("Content-Range", f"bytes {a}-{b}/{len(DATA)}")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data[:-1] if bad and self.path=="/short" else data)

class ParallelTests(unittest.TestCase):
    def test_ranges(self):
        server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                target=Path(d)/"file"
                url=f"http://127.0.0.1:{server.server_port}"
                digest=hashlib.sha256(DATA).hexdigest()
                for workers in (1,2,8,16):
                    download(url+"/ok",target,workers,4096,digest)
                    self.assertEqual(target.read_bytes(),DATA)
                for route in ("/ignore","/changed","/short"):
                    with self.assertRaises(OSError):
                        download(url+route,target,4,4096,digest)
                    self.assertEqual(target.read_bytes(),DATA)
                with self.assertRaises(OSError):
                    download(url+"/ok",target,4,4096,"0"*64)
                self.assertEqual(list(Path(d).iterdir()),[target])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
