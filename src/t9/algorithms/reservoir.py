"""Reservoir sampling (Algorithm R, own implementation).

Keeps a uniform sample of s items from the stream. The top-k are the most
frequent sampled items, with counts scaled by N/s.
"""
import random
from collections import Counter

from ..budget import model_size_bytes
from .base import TopKAlgorithm


class ReservoirSampling(TopKAlgorithm):
    name = "reservoir"

    def __init__(self, s, seed=0):
        self.s = s
        self.sample = []
        self.n = 0
        self._rng = random.Random(seed)

    def update(self, item):
        self.n += 1
        if len(self.sample) < self.s:
            self.sample.append(item)            # reservoir not full yet: keep everything
        else:
            # Item number n replaces a random slot with probability s/n, which keeps
            # every item seen so far equally likely to be in the sample.
            slot = self._rng.randrange(self.n)
            if slot < self.s:
                self.sample[slot] = item

    def topk(self, k):
        # A sample of s out of n items under-counts by n/s, so scale counts back up.
        scale = self.n / max(len(self.sample), 1)
        return [(i, round(c * scale)) for i, c in Counter(self.sample).most_common(k)]

    def size_bytes(self):
        return model_size_bytes("reservoir", s=self.s)
