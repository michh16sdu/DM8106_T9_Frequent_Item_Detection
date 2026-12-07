"""Library-backed algorithms: Apache DataSketches (C++ with Python bindings) and pyprobables (pure Python)."""
import datasketches as ds
from probables import HeavyHitters

from ..budget import model_size_bytes
from .base import TopKAlgorithm
from .candidates import CandidateSet


class DSFrequent(TopKAlgorithm):
    """DataSketches frequent-items sketch.

    Same family as our own Misra-Gries (a counter summary), but not the same algorithm:
    when its hash map fills up (at 75% of 2**lg_max_k slots) it purges by subtracting the
    median count instead of decrementing by one, and it reports upper-bound estimates
    (count + the total amount purged). So at the same byte budget it keeps fewer counters
    than misra_gries but its counts are more accurate.
    """
    name = "ds_frequent"

    def __init__(self, lg_max_k):
        self.lg_max_k = lg_max_k
        self.sketch = ds.frequent_strings_sketch(lg_max_k)

    def update(self, item):
        self.sketch.update(item)

    def topk(self, k):
        # NO_FALSE_NEGATIVES returns every item that could be frequent; rows are
        # (item, estimate, lower bound, upper bound). Rank by the estimate.
        rows = self.sketch.get_frequent_items(ds.frequent_items_error_type.NO_FALSE_NEGATIVES)
        by_estimate = sorted(rows, key=lambda r: r[1], reverse=True)[:k]
        return [(item, estimate) for item, estimate, _lower, _upper in by_estimate]

    def size_bytes(self):
        return model_size_bytes("ds_frequent", lg_max_k=self.lg_max_k)


class DSCountMin(TopKAlgorithm):
    """DataSketches Count-Min sketch + candidate set for top-k."""
    name = "ds_count_min"

    def __init__(self, depth, width, candidates, seed=0):
        self.depth, self.width, self.n_candidates = depth, width, candidates
        self.sketch = ds.count_min_sketch(depth, width, seed + 1)
        self.cands = CandidateSet(candidates)

    def update(self, item):
        # The sketch has no way to list its items, so after every update the
        # item's fresh estimate is offered to a small set of top candidates.
        self.sketch.update(item, 1)
        self.cands.offer(item, self.sketch.get_estimate(item))

    def topk(self, k):
        return self.cands.top(k)

    def size_bytes(self):
        return model_size_bytes("ds_count_min", depth=self.depth, width=self.width,
                                candidates=self.n_candidates)


class PPHeavyHitters(TopKAlgorithm):
    """pyprobables HeavyHitters: a Count-Min sketch plus its own list of the top items.

    The library's equivalent of our CandidateSet design; it is deterministic (no seed).
    """
    name = "pp_heavy_hitters"

    def __init__(self, depth, width, candidates):
        self.depth, self.width, self.n_candidates = depth, width, candidates
        self.sketch = HeavyHitters(num_hitters=candidates, width=width, depth=depth)

    def update(self, item):
        self.sketch.add(item)

    def topk(self, k):
        ranked = sorted(self.sketch.heavy_hitters.items(), key=lambda kv: kv[1], reverse=True)
        return ranked[:k]

    def size_bytes(self):
        return model_size_bytes("pp_heavy_hitters", depth=self.depth, width=self.width,
                                candidates=self.n_candidates)
