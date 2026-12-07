"""Theoretical memory model and budget -> parameter conversion.

Every method is sized from the same byte model, so a budget of B bytes gives
each method the same amount of "logical" memory regardless of Python object
overhead. Measured memory (see measure.py) is reported separately.

Because parameters are derived from the budget, the budget cannot be exceeded
by construction; `check_budget` is a sanity check on the finished structure.
"""
from dataclasses import dataclass

# Byte model (bytes per logical element). Change here to change it everywhere.
ITEM_ID_BYTES = 8          # item identifier (uint64)
COUNT_BYTES = 8            # exact counter (uint64)
SKETCH_CELL_BYTES = 4      # sketch cell (int32/uint32)
SPACE_SAVING_ERR_BYTES = 8  # per-entry overestimation error

MISRA_GRIES_ENTRY = ITEM_ID_BYTES + COUNT_BYTES
SPACE_SAVING_ENTRY = ITEM_ID_BYTES + COUNT_BYTES + SPACE_SAVING_ERR_BYTES
CANDIDATE_ENTRY = ITEM_ID_BYTES + COUNT_BYTES  # heap entry for sketch top-k
SAMPLE_ENTRY = ITEM_ID_BYTES

METHODS = ("misra_gries", "space_saving", "count_min", "count_sketch", "reservoir",
           "ds_frequent", "ds_count_min", "pp_heavy_hitters")

# Apache DataSketches stores 64-bit cells and a hash map of 2**lg_max_k slots.
DS_CELL_BYTES = 8
DS_SLOT_BYTES = ITEM_ID_BYTES + COUNT_BYTES


class BudgetError(ValueError):
    """Budget too small for the method, or a structure exceeds its budget."""


@dataclass(frozen=True)
class Params:
    method: str
    budget_bytes: int
    values: dict

    def __getitem__(self, key):
        return self.values[key]


def params_for_budget(method, budget_bytes, *, depth=4, candidates=100):
    """Convert a byte budget into algorithm parameters.

    depth: number of rows d for the sketches.
    candidates: size k' of the top-k candidate heap kept next to a sketch.
    """
    if budget_bytes <= 0:
        raise BudgetError("budget must be positive")

    if method == "misra_gries":
        values = {"k": budget_bytes // MISRA_GRIES_ENTRY}  # number of counters
    elif method == "space_saving":
        values = {"k": budget_bytes // SPACE_SAVING_ENTRY}
    elif method in ("count_min", "count_sketch", "pp_heavy_hitters"):
        # The candidate heap is paid for first; the rest of the budget becomes the
        # depth x width table, so width = remaining cells / depth.
        heap_bytes = candidates * CANDIDATE_ENTRY
        cells = (budget_bytes - heap_bytes) // SKETCH_CELL_BYTES
        values = {"depth": depth, "width": cells // depth, "candidates": candidates}
    elif method == "reservoir":
        values = {"s": budget_bytes // SAMPLE_ENTRY}  # number of sampled items
    elif method == "ds_frequent":
        # DataSketches sizes its hash map as 2**lg_max_k slots, so round down to a power of two.
        slots = budget_bytes // DS_SLOT_BYTES
        values = {"lg_max_k": slots.bit_length() - 1}
        if values["lg_max_k"] < 3:  # DataSketches minimum map size is 2**3 slots
            raise BudgetError(f"{budget_bytes} B is too small for {method} (min 128 B)")
    elif method == "ds_count_min":
        cells = (budget_bytes - candidates * CANDIDATE_ENTRY) // DS_CELL_BYTES
        values = {"depth": depth, "width": cells // depth, "candidates": candidates}
    else:
        raise BudgetError(f"unknown method {method!r}; expected one of {METHODS}")

    # A zero or negative parameter means the budget cannot hold even a minimal structure.
    if any(v < 1 for v in values.values()):
        raise BudgetError(f"{budget_bytes} B is too small for {method} ({values})")
    return Params(method, int(budget_bytes), values)


def model_size_bytes(method, **p):
    """Size of a structure with parameters p under the byte model."""
    if method == "misra_gries":
        return p["k"] * MISRA_GRIES_ENTRY
    if method == "space_saving":
        return p["k"] * SPACE_SAVING_ENTRY
    if method in ("count_min", "count_sketch", "pp_heavy_hitters"):
        return (p["depth"] * p["width"] * SKETCH_CELL_BYTES
                + p["candidates"] * CANDIDATE_ENTRY)
    if method == "reservoir":
        return p["s"] * SAMPLE_ENTRY
    if method == "ds_frequent":
        return (1 << p["lg_max_k"]) * DS_SLOT_BYTES
    if method == "ds_count_min":
        return (p["depth"] * p["width"] * DS_CELL_BYTES
                + p["candidates"] * CANDIDATE_ENTRY)
    if method == "exact":
        return p["distinct"] * (ITEM_ID_BYTES + COUNT_BYTES)
    raise BudgetError(f"unknown method {method!r}")


def check_budget(size_bytes, budget_bytes):
    if size_bytes > budget_bytes:
        raise BudgetError(f"structure uses {size_bytes} B > budget {budget_bytes} B")
