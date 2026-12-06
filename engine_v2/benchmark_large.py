"""Large-file Windows comparison; process metrics include local HTTP server."""
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import time
import statistics
import psutil
from engine_v2 import benchmark_controlled as controlled
from engine_v2.oape2 import download

def main():
    controlled.Handler.protocol_version="HTTP/1.1"
    proc=psutil.Process()
    for mib in (128,512):
        controlled.DATA=bytes(range(256))*(mib*4096)
        digest=hashlib.sha256(controlled.DATA).hexdigest()
        for name,rate,delay,per in (("shared50",50,.04,False),("shared200",200,.1,False),("per20",20,.08,True)):
            server=controlled.Server(rate*1e6/8,delay,per)
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with tempfile.TemporaryDirectory() as d:
                    for workers in (8,16,24,32,0):
                        speeds=[]
                        for repeat in range(2):
                            samples=[]
                            cpu=proc.cpu_times()
                            io=proc.io_counters()
                            start=time.monotonic()
                            def sample(event):
                                samples.append(dict(event,rss=proc.memory_info().rss,cpu=proc.cpu_percent(None)))
                            proc.cpu_percent(None)
                            result=download(f"http://127.0.0.1:{server.server_port}",Path(d)/"file",digest,workers=workers or 16,max_workers=workers or 32,adaptive=not workers,on_sample=sample)
                            elapsed=time.monotonic()-start
                            end=proc.cpu_times()
                            speed=result["bytes"]/result["seconds"]/1e6
                            speeds.append(speed)
                            print(json.dumps(dict(mib=mib,scenario=name,workers=workers or "adaptive",repeat=repeat,MBps=speed,cpu_core_percent=100*((end.user+end.system)-(cpu.user+cpu.system))/elapsed,peak_sampled_rss=max([s["rss"] for s in samples]+[proc.memory_info().rss]),write_bytes=proc.io_counters().write_bytes-io.write_bytes,samples=samples)),flush=True)
                        print(f"mib={mib} scenario={name} workers={workers or 'adaptive'} median={statistics.median(speeds):.3f} MB/s",flush=True)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()
if __name__=="__main__":
    main()
