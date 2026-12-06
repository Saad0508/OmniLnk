"""Monotonic rolling throughput estimator (Mbps); never modifies progress."""
from collections import deque
import math

class SpeedMeter:
    def __init__(self, window=2.0):
        self.window=window
        self.reset(0,{})
    def reset(self, now, counts):
        self.last=now
        self.counts=dict(counts)
        self.samples=deque()
        self.rates={}
        self.last_activity=dict.fromkeys(counts,now)
    def update(self, now, counts):
        dt=now-self.last
        if dt<=0:return dict(self.rates)
        delta={ip:max(0,n-self.counts.get(ip,n)) for ip,n in counts.items()}
        # Reset only the affected interface after a retry rollback.
        for ip,n in counts.items():
            if n<self.counts.get(ip,n):
                for _,_,d in self.samples: d.pop(ip,None)
                self.rates[ip]=0.0
                self.last_activity[ip]=now-self.window
            elif delta[ip]: self.last_activity[ip]=now
        self.samples.append((self.last,now,delta))
        self.last=now
        self.counts=dict(counts)
        cutoff=now-self.window
        while self.samples and self.samples[0][1]<=cutoff:self.samples.popleft()
        span=min(self.window,now-self.samples[0][0])
        result={}
        for ip in counts:
            raw=sum(d.get(ip,0)*max(0,b-max(a,cutoff))/(b-a) for a,b,d in self.samples)*8/1e6/span
            old=self.rates.get(ip,raw)
            tau=.35 if abs(raw-old)>max(.5,old*.5) else .8
            alpha=1-math.exp(-dt/tau)
            result[ip]=0.0 if now-self.last_activity.get(ip,now)>=self.window else old+alpha*(raw-old)
        self.rates=result
        return dict(result)
