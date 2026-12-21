from ..budget import params_for_budget
from .base import TopKAlgorithm
from .count_sketch import CountSketch
from .library_algorithms import DSCountMin, DSFrequent, PPHeavyHitters
from .exact import ExactCounter
from .misra_gries import MisraGries
from .reservoir import ReservoirSampling
from .space_saving import SpaceSaving

# Per-update algorithms. name -> class. Library-backed: ds_* and pp_*; own: the rest.
# Spark's batch algorithms live in t9.spark_runners (they run on DataFrames).
CLASSES = {
    "misra_gries": MisraGries,
    "space_saving": SpaceSaving,
    "count_sketch": CountSketch,
    "reservoir": ReservoirSampling,
    "ds_frequent": DSFrequent,
    "ds_count_min": DSCountMin,
    "pp_heavy_hitters": PPHeavyHitters,
}
SEEDED = {"count_sketch", "reservoir", "ds_count_min"}
REGISTRY = ("exact", *CLASSES)


def make_factory(name, memory_limit_bytes=None, options=None, seed=0):
    """Zero-argument factory building `name` sized to the memory limit (bytes).

    options: {"depth": d, "candidates": k'} for the sketches. "exact" is the
    unbounded baseline and ignores the limit.
    """
    if name == "exact":
        return ExactCounter
    if name not in CLASSES:
        raise KeyError(f"unknown algorithm {name!r}; available: {list(REGISTRY)}")
    if memory_limit_bytes is None:
        raise ValueError(f"{name} needs memory_limit_bytes")

    # Turn the byte budget into the algorithm's own parameters (counters, width, ...).
    opts = options or {}
    kwargs = {"depth": opts.get("depth", 4), "candidates": opts.get("candidates", 100)}
    params = params_for_budget(name, memory_limit_bytes, **kwargs).values
    if name not in SEEDED:
        return lambda: CLASSES[name](**params)

    # Randomised algorithms: repeat i uses seed + i, so repeats differ but stay reproducible.
    def build(repeat=0):
        return CLASSES[name](**params, seed=seed + repeat)
    build.seeded = True   # tells measure() to pass the repeat index
    return build


__all__ = ["TopKAlgorithm", "ExactCounter", "REGISTRY", "CLASSES", "make_factory"]
