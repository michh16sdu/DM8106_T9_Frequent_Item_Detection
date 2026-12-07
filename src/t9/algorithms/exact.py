"""Baseline: manual exact count, one pass, one dict entry per distinct item."""
from ..budget import model_size_bytes
from .base import TopKAlgorithm


class ExactCounter(TopKAlgorithm):
    name = "exact"

    def __init__(self):
        self.counts = {}

    def update(self, item):
        if item in self.counts:
            self.counts[item] += 1
        else:
            self.counts[item] = 1

    def topk(self, k):
        return sorted(self.counts.items(), key=lambda kv: kv[1], reverse=True)[:k]

    def size_bytes(self):
        return model_size_bytes("exact", distinct=len(self.counts))
