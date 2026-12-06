import sys, tempfile, threading, unittest, re
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import downloader

DATA=bytes(range(256))*8192
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args): pass
    def do_GET(self):
        large=self.path=='/large'
        size=20*1024**3 if large else len(DATA)
        h=self.headers.get('Range')
        if h and self.path!='/plain':
            a,b=map(int,re.fullmatch(r'bytes=(\d+)-(\d+)',h).groups())
            if self.path=='/reject' and b>a:
                self.send_response(403); self.send_header('Content-Length','0'); self.end_headers(); return
            body=DATA[a:b+1] if not large else b'x'
            self.send_response(206)
            self.send_header('Content-Range',f'bytes {a}-{b}/{size}')
        else:
            body=DATA; self.send_response(200)
        self.send_header('ETag','"stable"')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        try: self.wfile.write(body)
        except OSError: pass

class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.server.daemon_threads=True
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
        self.url=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
    def run_case(self,route):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'out'; reports=[]; statuses=[]
            downloader.download(self.url+route,str(p),['127.0.0.1'],threading.Event(),lambda *a:reports.append(a),status=statuses.append)
            self.assertEqual(p.read_bytes(),DATA)
            self.assertEqual(reports[-1][0],len(DATA))
            return statuses
    def test_real_ranges(self): self.run_case('/range')
    def test_no_ranges(self): self.run_case('/plain')
    def test_rejected_ranges_fallback(self):
        self.assertTrue(any('restarting' in s for s in self.run_case('/reject')))
    def test_large_metadata_cancel_without_preallocation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'out'; cancel=threading.Event()
            def report(n,total,*args):
                self.assertEqual(total,20*1024**3); cancel.set()
            with self.assertRaises(downloader.Cancelled):
                downloader.download(self.url+'/large',str(p),['127.0.0.1'],cancel,report)
            self.assertFalse(p.exists())
            self.assertEqual(list(Path(d).iterdir()),[])
if __name__=='__main__': unittest.main()
