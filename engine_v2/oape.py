"""OAPE experimental policy: compare measured throughput, not link speed."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Config:
    workers: int = 2
    buffer: int = 256*1024

class Policy:
    def __init__(self, memory_budget=64*1024*1024, max_workers=16):
        if memory_budget < 65536 or not 1 <= max_workers <= 16:
            raise ValueError("Invalid limits")
        self.memory_budget = memory_budget
        self.max_workers = max_workers
        self.best = Config(min(2,max_workers),256*1024)
        if not self.allowed(self.best):
            self.best = Config(1,65536)
        self.speed = None

    def allowed(self, config):
        return (1 <= config.workers <= self.max_workers
                and config.buffer in (65536,262144,1048576,4194304)
                and config.workers*config.buffer <= self.memory_budget)

    def candidates(self):
        c = self.best
        options = [Config(max(1,c.workers//2),c.buffer),
                   Config(min(self.max_workers,c.workers*2),c.buffer)]
        options += [Config(c.workers,b) for b in (65536,262144,1048576,4194304)]
        return list(dict.fromkeys(x for x in options if x != c and self.allowed(x)))

    def observe(self, config, reference_samples, trial_samples):
        """Paired reference/trial windows; retain only sustained gains."""
        if not self.allowed(config) or len(reference_samples)!=len(trial_samples) or len(trial_samples)<3:
            raise ValueError("Invalid trial")
        if any(not math.isfinite(x) or x<=0 for x in [*reference_samples,*trial_samples]):
            raise ValueError("Invalid throughput")
        from statistics import median
        ratios = [b/a for a,b in zip(reference_samples,trial_samples)]
        gain = median(ratios)
        cheaper = config.workers <= self.best.workers and config.workers*config.buffer < self.best.workers*self.best.buffer
        if (gain >= 1.05 and sum(r>=1.05 for r in ratios)>=2) or (cheaper and gain>=0.99 and min(ratios)>=0.95):
            self.best = config
            self.speed = median(trial_samples)
            return True
        self.speed = median(reference_samples)
        return False
