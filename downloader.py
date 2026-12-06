"""Source-bound HTTP downloads with validated ranges and atomic output."""
import os, re, tempfile, threading, time, collections, logging
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
import urllib3

class Cancelled(Exception): pass

def pool(ip):
    return urllib3.PoolManager(source_address=(ip, 0), maxsize=8, block=True, timeout=urllib3.Timeout(connect=8, read=8), retries=False)

def download(url, destination, interfaces, cancel, report, pause=None, workers_per_network=2, worker_weights=None, status=None):
    def notify(message):
        logging.getLogger(__name__).warning(message)
        if status: status(message)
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
        probe = None
        for j, client in enumerate(clients):
            try:
                probe = client.request('GET',url,headers={**headers,'Range':'bytes=0-0'},preload_content=False,redirect=False,pool_timeout=5)
                if probe.status in (200,206,301,302,303,307,308): break
                probe.close(); probe.release_conn(); probe = None
            except (OSError, urllib3.exceptions.HTTPError): continue
        if probe is None: raise IOError('No network could reach the server')
        # Follow redirects explicitly, retaining source binding.
        from urllib.parse import urljoin
        for _ in range(8):
            if probe.status not in (301,302,303,307,308): break
            target = probe.headers.get('Location'); probe.close(); probe.release_conn()
            if not target: raise IOError('Invalid redirect')
            url = urljoin(url,target)
            if urlsplit(url).scheme not in ('http','https'): raise ValueError('Unsupported redirect')
            probe = clients[j].request('GET',url,headers={**headers,'Range':'bytes=0-0'},preload_content=False,redirect=False,pool_timeout=5)
        with tempfile.TemporaryDirectory(prefix='.bondx-',dir=os.path.dirname(os.path.abspath(destination))) as tmp:
            result = os.path.join(tmp,'complete')
            if probe.status == 200:
                size = probe.headers.get('Content-Length'); size = int(size) if size else None
                report(0,size,0,dict(counts))
                consume(probe,result,interfaces[j],size,size)
            elif probe.status == 206:
                match = re.fullmatch(r'bytes 0-0/(\d+)',probe.headers.get('Content-Range',''))
                etag = probe.headers.get('ETag'); modified = probe.headers.get('Last-Modified')
                probe.close(); probe.release_conn()
                if not match: raise IOError('Invalid range response')
                size = int(match[1]); report(0,size,0,dict(counts))
                if size <= 0: raise IOError('Empty range response')
                workers = max(1, min(8, int(workers_per_network)))
                # Small shared ranges, with faster workers naturally taking more work.
                pending = collections.deque([(0,size-1,0)])
                condition = threading.Condition()
                active = 0
                failure = []
                rates = [None]*len(clients)
                limits = [max(1,min(workers,int((worker_weights or {}).get(ip,workers)))) for ip in interfaces]
                desired = [min(2,n) for n in limits]
                running = [0]*len(clients)
                successes = [0]*len(clients)
                window_bytes = [0]*len(clients)
                window_start = [time.monotonic()]*len(clients)
                baseline = [None]*len(clients)
                direction = [1]*len(clients)
                cooldown = [0.0]*len(clients)
                committed = dict.fromkeys(interfaces,0)
                inflight = {}
                completed = []
                last_publish = 0.0
                with open(result,'wb'): pass
                def publish(force=False):
                    nonlocal last_publish
                    now=time.monotonic()
                    if not force and now-last_publish<.15: return
                    last_publish=now
                    counts.update(committed)
                    for ip,n in inflight.values(): counts[ip] += n
                    n=sum(counts.values())
                    report(n,size,n/max(time.monotonic()-started,.01),dict(counts))
                def worker(j):
                    nonlocal active
                    ip=interfaces[j]
                    consecutive=0
                    while True:
                        check()
                        with condition:
                            while not failure and ((not pending and active) or (pending and (running[j]>=desired[j] or time.monotonic()<cooldown[j]))):
                                condition.wait(.1)
                                if cancel.is_set() or stop.is_set(): return
                            if failure or not pending: return
                            a,b,attempt=pending.popleft()
                            target=int((rates[j] or 1024*1024)*.75)
                            target=max(256*1024,min(16*1024*1024,target))
                            if b-a+1<16*1024*1024: target=min(target,max(256*1024,(b-a+1)//max(1,sum(desired))))
                            end=min(b,a+target-1)
                            if end<b: pending.appendleft((end+1,b,attempt))
                            active+=1; running[j]+=1
                        path=result
                        response=None
                        n=0
                        t=time.monotonic()
                        error=None
                        try:
                            h={**headers,'Range':f'bytes={a}-{end}'}
                            if etag and not etag.startswith('W/'): h['If-Match']=etag
                            elif modified: h['If-Unmodified-Since']=modified
                            response=clients[j].request('GET',url,headers=h,preload_content=False,redirect=False,pool_timeout=5)
                            if response.status!=206 or response.headers.get('Content-Range')!=f'bytes {a}-{end}/{size}' or (etag and response.headers.get('ETag')!=etag):
                                raise IOError(f'Range rejected or representation changed (HTTP {response.status})')
                            if modified and response.headers.get('Last-Modified')!=modified:
                                raise IOError('Server changed file')
                            with open(path,'r+b',buffering=0) as f:
                                f.seek(a)
                                last_read=time.monotonic()
                                while True:
                                    check()
                                    before=time.monotonic()
                                    chunk=response.read(256*1024)
                                    if not chunk: break
                                    # Bound prolonged low-rate transfers when other links can help.
                                    if pause is None or not pause.is_set():
                                        if len(clients)>1 and n>=256*1024 and before-last_read<1 and time.monotonic()-t>12 and n/max(.01,time.monotonic()-t)<32768 and any(k!=j and rates[k] and rates[k]>131072 for k in range(len(clients))):
                                            raise IOError('Range stalled below useful throughput')
                                    last_read=time.monotonic()
                                    n+=len(chunk)
                                    if n>end-a+1: raise IOError('Oversized range')
                                    if f.write(chunk)!=len(chunk): raise IOError('Short disk write')
                                    with lock:
                                        inflight[a]=(ip,n); publish()
                            if n!=end-a+1: raise IOError('Incomplete range')
                        except Exception as exc:
                            error=exc
                            if not isinstance(exc,Cancelled): notify(f'Range retry on interface {j+1}: {type(exc).__name__}' + (f' (HTTP {response.status})' if response is not None else ''))
                        finally:
                            if response is not None:
                                if error is not None: response.close()
                                response.release_conn()
                            with lock:
                                inflight.pop(a,None)
                                if error is None: committed[ip]+=n
                                publish()
                            with condition:
                                active-=1; running[j]-=1
                                if error is None:
                                    completed.append((a,end))
                                    speed=n/max(.01,time.monotonic()-t)
                                    rates[j]=speed if rates[j] is None else .7*rates[j]+.3*speed
                                    consecutive=0
                                    successes[j]+=1
                                    window_bytes[j]+=n
                                    now=time.monotonic()
                                    elapsed=now-window_start[j]
                                    if elapsed>=2 and successes[j]>=2 and pending:
                                        measured=window_bytes[j]/elapsed
                                        if baseline[j] is not None and measured<baseline[j]*1.05:
                                            direction[j]=-direction[j]
                                        baseline[j]=measured
                                        candidate=desired[j]+direction[j]
                                        if not 1<=candidate<=limits[j]:
                                            direction[j]=-direction[j]
                                            candidate=desired[j]+direction[j]
                                        desired[j]=max(1,min(limits[j],candidate))
                                        window_bytes[j]=0; window_start[j]=now; successes[j]=0
                                elif isinstance(error,Cancelled):
                                    failure.append(error); stop.set()
                                elif attempt>=max(5,len(clients)*3):
                                    failure.append(error); stop.set()
                                else:
                                    pending.appendleft((a,end,attempt+1))
                                    consecutive+=1
                                    successes[j]=0; desired[j]=max(1,desired[j]-1)
                                    baseline[j]=None; window_bytes[j]=0; window_start[j]=time.monotonic()
                                    cooldown[j]=time.monotonic()+min(3,.25*2**min(consecutive,4))
                                condition.notify_all()
                        if error is not None:
                            if stop.is_set(): return
                            if cancel.wait(min(3,.25*2**min(consecutive,4))): return
                with ThreadPoolExecutor(max_workers=len(clients)*workers) as ex:
                    futures=[ex.submit(worker,j) for j in range(len(clients)) for _ in range(limits[j])]
                    for f in futures:
                        try: f.result()
                        except Cancelled:
                            if not failure: raise
                if failure:
                    if cancel.is_set() or isinstance(failure[0],Cancelled): raise Cancelled('Download cancelled')
                    if not isinstance(failure[0],(urllib3.exceptions.HTTPError, IOError)) or isinstance(failure[0],OSError) and failure[0].errno is not None: raise failure[0]
                    notify('Parallel transfer failed; restarting on one connection')
                    stop.clear()
                    for k in counts: counts[k]=0
                    report(0,size,0,dict(counts))
                    response=clients[j].request('GET',url,headers=headers,preload_content=False,redirect=False,pool_timeout=5)
                    if response.status!=200 or response.headers.get('Content-Length')!=str(size) or (etag and response.headers.get('ETag')!=etag) or (modified and response.headers.get('Last-Modified')!=modified):
                        response.close(); response.release_conn(); raise IOError('Single connection fallback rejected or file changed')
                    consume(response,result,interfaces[j],size,size)
                    check(); os.replace(result,destination); return
                check()
                with lock: publish(force=True)
                offset=0
                for a,b in sorted(completed):
                    check()
                    if a!=offset: raise IOError('Missing or overlapping range')
                    offset=b+1
                if offset!=size: raise IOError('Missing range')
                if os.path.getsize(result)!=size: raise IOError('File size verification failed')
            else:
                status=probe.status; probe.close(); probe.release_conn(); raise IOError(f'Server returned HTTP {status}')
            check(); os.replace(result,destination)
    finally:
        for c in clients: c.clear()
