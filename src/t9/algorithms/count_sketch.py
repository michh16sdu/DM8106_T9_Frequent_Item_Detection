"""Count Sketch (own implementation; no library provides it) + top-k candidate set.

d rows of w signed counters. An item adds sign_i(x) to one cell per row; the
estimate is the median over rows (unbiased). Hashing: crc32 of the item (stable
across processes, unlike Python's str hash), then seeded 2-universal hashes.
"""
import random
import statistics
import zlib

from ..budget import model_size_bytes
from .base import TopKAlgorithm
from .candidates import CandidateSet

_PRIME = (1 << 61) - 1


class CountSketch(TopKAlgorithm):
    name = "count_sketch"

    def __init__(self, depth, width, candidates, seed=0):
        self.depth, self.width, self.n_candidates = depth, width, candidates
        rng = random.Random(seed)
        # One (a, b) pair per row for the column hash and one for the sign hash,
        # drawn from the seed so the same seed always gives the same sketch.
        self._h = [(rng.randrange(1, _PRIME), rng.randrange(_PRIME)) for _ in range(depth)]
        self._s = [(rng.randrange(1, _PRIME), rng.randrange(_PRIME)) for _ in range(depth)]
        self.table = [[0] * width for _ in range(depth)]   # depth x width signed counters
        self.cands = CandidateSet(candidates)

    def _key(self, item):
        """Stable integer for an item (crc32, not Python's per-process randomised str hash)."""
        return zlib.crc32(str(item).encode())

    def _cell(self, key, hash_params):
        """Column this key maps to in one row: 2-universal hash, reduced to the width."""
        a, b = hash_params
        return ((a * key + b) % _PRIME) % self.width

    @staticmethod
    def _sign(key, sign_params):
        """+1 or -1 for this key in one row (low bit of a second 2-universal hash)."""
        a, b = sign_params
        return 1 if ((a * key + b) % _PRIME) & 1 else -1

    def _add(self, key):
        """Add the key's signed +1 to one cell in every row."""
        for row, h, s in zip(self.table, self._h, self._s):
            row[self._cell(key, h)] += self._sign(key, s)

    def _estimate(self, key):
        """Median over rows of (sign * cell): each row is an unbiased estimate of the count."""
        votes = []
        for row, h, s in zip(self.table, self._h, self._s):
            votes.append(self._sign(key, s) * row[self._cell(key, h)])
        return statistics.median(votes)

    def update(self, item):
        key = self._key(item)
        self._add(key)
        # The sketch cannot list its items, so the best estimates are tracked separately.
        self.cands.offer(item, self._estimate(key))

    def topk(self, k):
        return self.cands.top(k)

    def size_bytes(self):
        return model_size_bytes("count_sketch", depth=self.depth, width=self.width,
                                candidates=self.n_candidates)
