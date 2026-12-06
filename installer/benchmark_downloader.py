"""Controlled shared-link bandwidth and latency model; not physical network testing."""
import time, tempfile, threading, statistics
from pathlib import Path
from unittest.mock import patch
from test_downloader import DATA, Response, downloader

class Link:
    def __init__(self, rate, latency):
        self.rate=rate
        self.latency=latency
        self.lock=threading.Lock()
        self.next=0
    def request(self, method, url, headers, **kwargs):
        time.sleep(self.latency)
        a,b=map(int,headers['Range'][6:].split('-'))
        response=Response(a,b)
        read=response.read
        def limited(n):
            data=read(n)
            with self.lock:
                self.next=max(time.monotonic(),self.next)+len(data)/self.rate
                end=self.next
            time.sleep(max(0,end-time.monotonic()))
            return data
        response.read=limited
        return response
    def clear(self): pass

def run(ips):
    links={'slow':Link(2e6,.04),'fast':Link(6e6,.02)}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'file'
        reports=[]
        start=time.monotonic()
        with patch.object(downloader,'pool',side_effect=links.__getitem__):
            downloader.download('https://example.test/file',str(path),ips,threading.Event(),lambda *a:reports.append(a),workers_per_network=4)
        elapsed=time.monotonic()-start
        assert path.read_bytes()==DATA
        assert sum(reports[-1][3].values())==len(DATA)
        print(ips,round(len(DATA)/elapsed/1e6,3),'MB/s',reports[-1][3],flush=True)
        return len(DATA)/elapsed/1e6

if __name__=='__main__':
    results={'+'.join(ips):statistics.median(run(ips) for _ in range(3)) for ips in (['slow'],['fast'],['slow','fast'])}
    print('Median MB/s:',results,flush=True)
    assert results['slow+fast']>max(results['slow'],results['fast']), 'Combined throughput must beat fastest single link'
