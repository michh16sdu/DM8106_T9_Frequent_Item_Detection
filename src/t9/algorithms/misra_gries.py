"""Misra-Gries frequent items (own implementation, classic form).

k-1 counters. A new item with no free counter decrements every counter and is
dropped. Every true count is underestimated by at most N/k. The decrement step
is O(k), which is the known cost of the classic formulation.
"""
from ..budget import model_size_bytes
from .base import TopKAlgorithm


class MisraGries(TopKAlgorithm):
    name = "misra_gries"

    def __init__(self, k):
        self.k = k
        self.counters = {}

    def update(self, item):
        counters = self.counters
        if item in counters:                    # tracked: count it
            counters[item] += 1
        elif len(counters) < self.k - 1:        # free counter: start tracking
            counters[item] = 1
        else:
            # No free counter: decrement everything (the new item is dropped, which
            # cancels one occurrence of each tracked item) and free zeroed counters.
            for key in list(counters):
                counters[key] -= 1
                if counters[key] == 0:
                    del counters[key]

    def topk(self, k):
        return sorted(self.counters.items(), key=lambda kv: kv[1], reverse=True)[:k]

    def size_bytes(self):
        return model_size_bytes("misra_gries", k=self.k)
