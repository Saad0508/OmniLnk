from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collections import Counter
import hashlib
from pathlib import Path
import tempfile
import threading
import unittest
from engine_v2.adaptive import download
from engine_v2.oape import Policy

DATA = bytes(range(256))*4096
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        a,b=map(int,self.headers["Range"][6:].split("-"))
        with self.server.lock:
            self.server.counts[a,b]+=1
            n=self.server.counts[a,b]
        fault=a==0 and b>0
        if fault and (self.path=="/permanent" or self.path=="/503" and n==1):
            self.send_error(503)
            return
        self.send_response(206)
        self.send_header("ETag",'"stable"')
        self.send_header("Content-Range",f"bytes {a}-{b}/{len(DATA)}")
        self.send_header("Content-Length",str(b-a+1))
        self.end_headers()
        data=DATA[a:b+1]
        self.wfile.write(data[:len(data)//2] if fault and self.path=="/short" and n==1 else data)

class RecoveryTests(unittest.TestCase):
    def test_recovery(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        server.lock=threading.Lock()
        server.counts=Counter()
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                target=Path(d)/"file"
                url=f"http://127.0.0.1:{server.server_port}"
                for route in ("/503","/short"):
                    server.counts.clear()
                    download(url+route,target,hashlib.sha256(DATA).hexdigest(),policy=Policy(max_workers=2),chunk_size=65536,retry_delay=0)
                    self.assertEqual(target.read_bytes(),DATA)
                    self.assertEqual(server.counts[0,65535],2)
                    self.assertTrue(all(n==1 for r,n in server.counts.items() if r!=(0,65535)))
                server.counts.clear()
                with self.assertRaises(OSError):
                    download(url+"/permanent",target,policy=Policy(max_workers=2),chunk_size=65536,retries=2,retry_delay=0)
                self.assertEqual(server.counts[0,65535],3)
                self.assertEqual(target.read_bytes(),DATA)
                self.assertEqual(list(Path(d).iterdir()),[target])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
