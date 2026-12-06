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
from speed_meter import SpeedMeter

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

class SpeedTests(unittest.TestCase):
    def test_constant_and_combined(self):
        m=SpeedMeter(); m.reset(0,{'a':0,'b':0})
        for i in range(1,25):
            r=m.update(i*.25,{'a':i*250000,'b':i*500000})
            self.assertAlmostEqual(r['a'],8)
            self.assertAlmostEqual(sum(r.values()),24)
    def test_bursts_and_stall(self):
        m=SpeedMeter(); m.reset(0,{'a':0})
        values=[]
        for i in range(1,33):
            values.append(m.update(i*.25,{'a':(i//2)*500000})['a'])
        self.assertTrue(all(7.5<v<8.5 for v in values[-8:]))
        self.assertEqual(m.update(10,{'a':8000000})['a'],0)
    def test_reset_and_rollback(self):
        m=SpeedMeter(); m.reset(0,{'a':0})
        self.assertEqual(m.update(1,{'a':1000000})['a'],8)
        self.assertEqual(m.update(2,{'a':500000})['a'],0)
        m.reset(3,{'a':500000})
        self.assertEqual(m.update(4,{'a':500000})['a'],0)
        self.assertGreater(m.update(5,{'a':1500000})['a'],0)
    def test_independent_stall_and_rollback(self):
        m=SpeedMeter(); m.reset(0,{'a':0,'b':0})
        m.update(1,{'a':1000000,'b':1000000})
        r=m.update(2,{'a':500000,'b':2000000})
        self.assertEqual(r['a'],0)
        self.assertAlmostEqual(r['b'],8)
        r=m.update(4,{'a':500000,'b':4000000})
        self.assertEqual(r['a'],0)
        self.assertAlmostEqual(r['b'],8)
    def test_irregular_intervals(self):
        m=SpeedMeter(); m.reset(0,{'a':0})
        for t in [.125,.5,1.125,2.75,4.0]:
            self.assertAlmostEqual(m.update(t,{'a':int(t*1000000)})['a'],8)

class ThroughputBenchmarks(unittest.TestCase):
    def test_controlled_links(self):
        results={}
        for ips in (['slow'],['fast'],['slow','fast']):
            with tempfile.TemporaryDirectory() as d:
                dest=os.path.join(d,'file')
                reports=[]
                start=time.monotonic()
                with patch.object(downloader,'pool',side_effect=lambda ip:Client(ip,False)):
                    downloader.download('https://example.test/file',dest,ips,threading.Event(),lambda *a:reports.append(a),workers_per_network=4)
                elapsed=time.monotonic()-start
                self.assertEqual(Path(dest).read_bytes(),DATA)
                self.assertEqual(sum(reports[-1][3].values()),len(DATA))
                results['+'.join(ips)]=round(len(DATA)/1e6/max(elapsed,.001),2)
        print('Synthetic throughput MB/s (not real network):',results)
    def test_retry_with_multiple_workers(self):
        reports=[]
        with tempfile.TemporaryDirectory() as d:
            dest=os.path.join(d,'file')
            with patch.object(downloader,'pool',side_effect=lambda ip:Client(ip,True)):
                downloader.download('https://example.test/file',dest,['slow','fast'],threading.Event(),lambda *a:reports.append(a),workers_per_network=4)
            self.assertEqual(Path(dest).read_bytes(),DATA)
        self.assertTrue(all(0<=r[0]<=len(DATA) and r[0]==sum(r[3].values()) for r in reports))
        self.assertEqual(reports[-1][0],len(DATA))

class DiagnosticsTests(unittest.TestCase):
    def test_adapter_delta(self):
        from network_diagnostics import compare
        a={'eth':dict(ipv4=['192.0.2.1'],up=True,received=100,sent=0)}
        b={'eth':dict(ipv4=['192.0.2.1'],up=True,received=1000100,sent=500000)}
        r=compare(a,b,1)['eth']
        self.assertEqual(r['receive_mbps'],8)
        self.assertEqual(r['send_mbps'],4)

if __name__=='__main__': unittest.main()
