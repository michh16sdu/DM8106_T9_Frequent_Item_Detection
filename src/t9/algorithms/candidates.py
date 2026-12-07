"""Bounded set of top-k candidates kept next to a sketch (sketches cannot enumerate items)."""
import heapq


class CandidateSet:
    """Keeps the `cap` items with the largest estimates seen so far.

    A min-heap with lazy deletion finds the weakest candidate; the heap is
    rebuilt when stale entries pile up, so memory stays O(cap).
    """

    def __init__(self, cap):
        self.cap = cap
        self.est = {}
        self._heap = []

    def offer(self, item, estimate):
        """Report a new estimate for `item`; keep it only if it is among the best `cap`."""
        est = self.est
        if item in est or len(est) < self.cap:
            # Already a candidate (update its estimate) or there is still room.
            est[item] = estimate
            heapq.heappush(self._heap, (estimate, item))
        else:
            # Full: the item replaces the weakest candidate only if it is stronger.
            weakest, weakest_item = self._weakest()
            if estimate <= weakest:
                return
            del est[weakest_item]
            est[item] = estimate
            heapq.heappush(self._heap, (estimate, item))

        # Updates leave stale heap entries behind; rebuild when there are too many.
        if len(self._heap) > 8 * self.cap + 64:
            self._heap = [(e, i) for i, e in est.items()]
            heapq.heapify(self._heap)

    def _weakest(self):
        """(estimate, item) of the weakest candidate, skipping stale heap entries."""
        heap, est = self._heap, self.est
        while True:
            e, i = heap[0]
            if est.get(i) == e:
                return e, i
            heapq.heappop(heap)

    def top(self, k):
        return sorted(self.est.items(), key=lambda kv: kv[1], reverse=True)[:k]
