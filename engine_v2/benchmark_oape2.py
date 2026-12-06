"""Compare live OAPE against fixed range downloads on controlled HTTP."""
import hashlib
from pathlib import Path
import tempfile
import threading
import statistics
from engine_v2 import benchmark_controlled as controlled
from engine_v2.parallel import download as fixed
from engine_v2.adaptive import download as adaptive

from engine_v2.oape2 import download as pooled

def main():
    controlled.Handler.protocol_version='HTTP/1.1'
    # Enough data for multiple paired trials at the initial chunk size.
    controlled.DATA=bytes(range(256))*131072
    digest=hashlib.sha256(controlled.DATA).hexdigest()
    for name,rate,delay,per_connection in [
        ("shared50",50,.04,False),("shared200",200,.1,False),
        ("per_connection20",20,.08,True)]:
        server=controlled.Server(rate*1e6/8,delay,per_connection)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                url=f"http://127.0.0.1:{server.server_port}"
                target=Path(d)/"file"
                for workers in (1,2,4,8,16,0,-1):
                    samples=[]
                    for _ in range(3):
                        result=(fixed(url,target,workers,262144,digest) if workers>0 else
                                (adaptive(url,target,digest,chunk_size=262144) if workers==0 else pooled(url,target,digest)))
                        samples.append(result["bytes"]/result["seconds"]/1e6)
                        if not workers:
                            print("adaptive final",result["configuration"],flush=True)
                    print(f"scenario={name} workers={workers if workers>0 else 'OAPE1' if workers==0 else 'OAPE2'} median={statistics.median(samples):.3f} MB/s",flush=True)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
if __name__=="__main__":
    main()
