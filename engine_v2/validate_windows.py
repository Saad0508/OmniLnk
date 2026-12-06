"""Run on Windows with independent internet links and a range-capable URL."""
import argparse
import json
import tempfile
from pathlib import Path
from engine_v2.windows_transport import Interface
from engine_v2.oape2 import download

def main():
    p=argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--sha256",required=True)
    p.add_argument("--adapter",nargs=3,action="append",required=True,metavar=("NAME","INDEX","IPV4"))
    args=p.parse_args()
    adapters=[Interface(name,int(index),ip) for name,index,ip in args.adapter]
    if len(adapters)!=2: p.error("Specify two adapters")
    with tempfile.TemporaryDirectory() as d:
        for selected in ([adapters[0]],[adapters[1]],adapters):
            result=download(args.url,Path(d)/"payload",args.sha256,workers=16,max_workers=32,interfaces=selected,on_sample=lambda s: print(json.dumps(s),flush=True))
            print(json.dumps(dict(adapters=[i.name for i in selected],MBps=result["bytes"]/result["seconds"]/1e6,**result)),flush=True)
if __name__=="__main__": main()
