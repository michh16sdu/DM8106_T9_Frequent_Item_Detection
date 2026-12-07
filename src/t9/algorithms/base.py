"""Common interface every top-k algorithm implements."""
from abc import ABC, abstractmethod


class TopKAlgorithm(ABC):
    name = "base"

    @abstractmethod
    def update(self, item):
        """Process one stream item."""

    def update_batch(self, items):
        """Process a chunk of items; override for vectorised implementations."""
        for item in items:
            self.update(item)

    @abstractmethod
    def topk(self, k):
        """Return up to k (item, estimated_count) pairs, most frequent first."""

    @abstractmethod
    def size_bytes(self):
        """Size of the structure under the theoretical byte model (budget.py)."""
