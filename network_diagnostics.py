"""Local adapter counter diagnostics; background traffic is not attributable to OmniLnk."""
import argparse
import json
import socket
import time
import psutil

def snapshot():
    counters=psutil.net_io_counters(pernic=True)
    stats=psutil.net_if_stats()
    return {name:dict(ipv4=[a.address for a in addresses if a.family==socket.AF_INET],
                      up=stats[name].isup if name in stats else None,
                      received=counters[name].bytes_recv,
                      sent=counters[name].bytes_sent)
            for name,addresses in psutil.net_if_addrs().items() if name in counters}

def compare(before,after,seconds):
    if seconds<=0: raise ValueError('Positive sample duration required')
    return {name:dict(ipv4=b['ipv4'],up=b['up'],
                      receive_mbps=max(0,b['received']-before[name]['received'])*8/1e6/seconds,
                      send_mbps=max(0,b['sent']-before[name]['sent'])*8/1e6/seconds)
            for name,b in after.items() if name in before}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Observe adapter traffic during a download; includes other applications.')
    parser.add_argument('--seconds',type=float,default=10)
    args=parser.parse_args()
    if args.seconds<=0: parser.error('seconds must be positive')
    start=time.monotonic()
    before=snapshot()
    time.sleep(args.seconds)
    print(json.dumps(compare(before,snapshot(),time.monotonic()-start),indent=2))
