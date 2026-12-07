"""Space-Saving (own implementation; no library provides it).

k counters. A new item replaces the item with the minimum count and inherits
that count + 1 (so counts are overestimates, with a recorded error). The
minimum is found with a lazy-deletion min-heap that is rebuilt when stale
entries accumulate, keeping memory O(k) and updates O(log k) amortised.
"""
import heapq

from ..budget import model_size_bytes
from .base import TopKAlgorithm


class SpaceSaving(TopKAlgorithm):
    name = "space_saving"

    def __init__(self, k):
        self.k = k
        self.counts = {}
        self.errors = {}
        self._heap = []

    def update(self, item):
        counts = self.counts

        # Case 1: already tracked -> count it.
        if item in counts:
            counts[item] += 1
            heapq.heappush(self._heap, (counts[item], item))

        # Case 2: a counter is still free -> start tracking the item.
        elif len(counts) < self.k:
            counts[item] = 1
            self.errors[item] = 0
            heapq.heappush(self._heap, (1, item))

        # Case 3: all counters used -> evict the item with the smallest count and
        # take over its counter. The newcomer's count may be too high by at most
        # the evicted count, which is stored as its error.
        else:
            min_count, victim = self._pop_minimum()
            del counts[victim]
            del self.errors[victim]
            counts[item] = min_count + 1
            self.errors[item] = min_count
            heapq.heappush(self._heap, (min_count + 1, item))

        # Every increment pushes a new heap entry, leaving old ones stale.
        # Rebuild from the live counters when the heap gets too large.
        if len(self._heap) > 8 * self.k + 64:
            self._heap = [(c, i) for i, c in counts.items()]
            heapq.heapify(self._heap)

    def _pop_minimum(self):
        """Remove and return (count, item) of the smallest live counter.

        Heap entries are only valid if they match the current count (lazy
        deletion): stale ones are skipped here.
        """
        heap = self._heap
        while True:
            count, item = heapq.heappop(heap)
            if self.counts.get(item) == count:
                return count, item

    def topk(self, k):
        return sorted(self.counts.items(), key=lambda kv: kv[1], reverse=True)[:k]

    def size_bytes(self):
        return model_size_bytes("space_saving", k=self.k)
