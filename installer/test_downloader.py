import io
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import downloader

DATA = bytes(range(256)) * 65536

class Response:
    def __init__(self, a, b, slow=False, fail=False):
        self.status=206
        self.headers={'Content-Range':f'bytes {a}-{b}/{len(DATA)}','ETag':'"test"'}
        self.stream=io.BytesIO(DATA[a:b+1])
        self.slow=slow
        self.fail=fail
        self.reads=0
    def read(self,n):
        self.reads+=1
        if self.fail and self.reads>1: raise OSError('connection lost')
        if self.slow: time.sleep(.005)
        return self.stream.read(n)
    def close(self): pass
    def release_conn(self): pass

class Client:
    def __init__(self,ip,fail):
        self.ip=ip
        self.fail=fail
    def request(self,method,url,headers,**kwargs):
        a,b=map(int,headers['Range'][6:].split('-'))
        return Response(a,b,self.ip=='slow',self.fail and self.ip=='slow' and b>a)
    def clear(self): pass

class Tests(unittest.TestCase):
    def run_case(self,fail):
        reports=[]
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,'file')
            with patch.object(downloader,'pool',side_effect=lambda ip:Client(ip,fail)):
                downloader.download('https://example.test/file',path,['slow','fast'],threading.Event(),lambda *args:reports.append(args),workers_per_network=1)
            self.assertEqual(Path(path).read_bytes(),DATA)
        self.assertTrue(all(0<=r[0]<=len(DATA) and r[0]==sum(r[3].values()) for r in reports))
        self.assertEqual(reports[-1][0],len(DATA))
        self.assertGreater(reports[-1][3]['fast'],reports[-1][3]['slow'])
    def test_adaptive(self): self.run_case(False)
    def test_failover(self): self.run_case(True)

if __name__=='__main__': unittest.main()
