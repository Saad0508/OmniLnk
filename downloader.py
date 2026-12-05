"""Source-bound HTTP downloads with validated ranges and atomic output."""
import os, re, tempfile, threading, time, shutil
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
import urllib3

class Cancelled(Exception): pass

def pool(ip):
    return urllib3.PoolManager(source_address=(ip, 0), timeout=urllib3.Timeout(connect=8, read=15), retries=False)

def download(url, destination, interfaces, cancel, report, pause=None, workers_per_network=2):
    if urlsplit(url).scheme not in ('http','https'): raise ValueError('Enter an HTTP or HTTPS link.')
    if not interfaces: raise ValueError('Select at least one network.')
    clients = [pool(ip) for ip in interfaces]
    lock = threading.Lock(); counts = dict.fromkeys(interfaces, 0); started = time.monotonic(); stop = threading.Event()
    def check():
        if cancel.is_set() or stop.is_set(): raise Cancelled('Download cancelled')
        while pause is not None and pause.is_set():
            if cancel.wait(.1) or stop.is_set(): raise Cancelled('Download cancelled')
    def consume(response, path, ip, expected, total):
        n = 0
        try:
            with open(path,'wb') as f:
                while True:
                    check(); chunk = response.read(256*1024)
                    if not chunk: break
                    f.write(chunk); n += len(chunk)
                    with lock:
                        counts[ip] += len(chunk)
                        report(sum(counts.values()), total, sum(counts.values())/max(time.monotonic()-started,.01), dict(counts))
            if expected is not None and n != expected: raise IOError('Incomplete response')
        finally: response.close(); response.release_conn()
    headers = {'Accept-Encoding':'identity'}
    try:
        check()
        probe = clients[0].request('GET',url,headers={**headers,'Range':'bytes=0-0'},preload_content=False,redirect=False)
        # Follow redirects explicitly, retaining source binding.
        from urllib.parse import urljoin
        for _ in range(8):
            if probe.status not in (301,302,303,307,308): break
            target = probe.headers.get('Location'); probe.close(); probe.release_conn()
            if not target: raise IOError('Invalid redirect')
            url = urljoin(url,target)
            if urlsplit(url).scheme not in ('http','https'): raise ValueError('Unsupported redirect')
            probe = clients[0].request('GET',url,headers={**headers,'Range':'bytes=0-0'},preload_content=False,redirect=False)
        with tempfile.TemporaryDirectory(prefix='.bondx-',dir=os.path.dirname(os.path.abspath(destination))) as tmp:
            result = os.path.join(tmp,'complete')
            if probe.status == 200:
                size = probe.headers.get('Content-Length'); size = int(size) if size else None
                report(0,size,0,dict(counts))
                consume(probe,result,interfaces[0],size,size)
            elif probe.status == 206:
                match = re.fullmatch(r'bytes 0-0/(\d+)',probe.headers.get('Content-Range',''))
                etag = probe.headers.get('ETag'); modified = probe.headers.get('Last-Modified')
                probe.close(); probe.release_conn()
                if not match: raise IOError('Invalid range response')
                size = int(match[1]); report(0,size,0,dict(counts)); workers = min(size, len(clients)*workers_per_network)
                if not workers: raise IOError('Empty range response')
                def part(i):
                    check(); a=i*size//workers; b=(i+1)*size//workers-1; j=i%len(clients)
                    h={**headers,'Range':f'bytes={a}-{b}'}
                    if etag and not etag.startswith('W/'): h['If-Match']=etag
                    elif modified: h['If-Unmodified-Since']=modified
                    r=clients[j].request('GET',url,headers=h,preload_content=False,redirect=False)
                    if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {a}-{b}/{size}' or (etag and r.headers.get('ETag')!=etag):
                        r.close(); r.release_conn(); raise IOError('Server changed file or rejected a range')
                    consume(r,os.path.join(tmp,str(i)),interfaces[j],b-a+1,size)
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    futures=[ex.submit(part,i) for i in range(workers)]
                    from concurrent.futures import as_completed
                    try:
                        for f in as_completed(futures): f.result()
                    except BaseException:
                        stop.set(); raise
                with open(result,'wb') as out:
                    for i in range(workers):
                        check()
                        with open(os.path.join(tmp,str(i)),'rb') as f: shutil.copyfileobj(f,out,256*1024)
                if os.path.getsize(result)!=size: raise IOError('File size verification failed')
            else:
                status=probe.status; probe.close(); probe.release_conn(); raise IOError(f'Server returned HTTP {status}')
            check(); os.replace(result,destination)
    finally:
        for c in clients: c.clear()
