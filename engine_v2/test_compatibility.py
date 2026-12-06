import hashlib
import tempfile
import threading
import unittest
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from engine_v2.oape2 import download

DATA=b'compatibility payload'*10000

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        if self.path=='/redirect':
            self.send_response(302)
            self.send_header('Location','/file')
            self.end_headers()
            return
        self.send_response(200)
        self.send_header('Content-Length',str(len(DATA)))
        self.end_headers()
        try: self.wfile.write(DATA)
        except OSError: pass

class CompatibilityTests(unittest.TestCase):
    def test_redirect_and_fallback(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                target=Path(d)/'file'
                url=f'http://127.0.0.1:{server.server_port}/redirect'
                result=download(url,target,hashlib.sha256(DATA).hexdigest())
                self.assertEqual(result['mode'],'single-stream')
                self.assertEqual(target.read_bytes(),DATA)
                with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):
                    download(url,target,'0'*64)
                self.assertEqual(target.read_bytes(),DATA)
                self.assertEqual(list(Path(d).iterdir()),[target])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
