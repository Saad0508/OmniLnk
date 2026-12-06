import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
from engine_v2.baseline import download

DATA = bytes(range(256))*4096

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(DATA)+(100 if self.path=="/short" else 0)))
        self.end_headers()
        self.wfile.write(DATA)

class BaselineTests(unittest.TestCase):
    def test_streaming_and_integrity(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                target = Path(directory)/"file.bin"
                url = f"http://127.0.0.1:{server.server_port}"
                digest = hashlib.sha256(DATA).hexdigest()
                for size in (4096, 262144, 1048576):
                    result = download(url, target, size, digest)
                    self.assertEqual(result["bytes"], len(DATA))
                    self.assertEqual(target.read_bytes(), DATA)
                for path, checksum in (("/", "0"*64), ("/short", None)):
                    with self.assertRaises(OSError):
                        download(url+path, target, expected_sha256=checksum)
                    self.assertEqual(target.read_bytes(), DATA)
                    self.assertEqual(list(Path(directory).iterdir()), [target])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

if __name__ == "__main__":
    unittest.main()
