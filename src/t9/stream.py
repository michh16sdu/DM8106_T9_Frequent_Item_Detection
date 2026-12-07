"""Stream sources over the time-sorted parquet file made by scripts/prepare_stream.py.

disk_stream   -> callable returning a generator; reads row batches sequentially
                 and yields one item at a time, nothing is kept (true stream).
memory_stream -> the whole column as a list (the "fits in memory" variant).
"""
import pyarrow.parquet as pq


PLAYER = "Player"  # derived column (not in the CSV): White then Black of every game, in game order


def _batch_items(batch, column):
    """The stream items contained in one parquet batch (a few thousand rows)."""
    if column != PLAYER:
        return batch.column(0).to_pylist()
    # Interleave: white_1, black_1, white_2, black_2, ... (two items per game).
    whites, blacks = batch.column(0).to_pylist(), batch.column(1).to_pylist()
    return [name for game in zip(whites, blacks) for name in game]


def disk_stream(path, column, max_rows=None, batch_size=65_536):
    """Callable that yields the column's items in file (= time) order, one at a time.

    The file is read in batches to keep reading fast, but only one batch is in
    memory at once and every call of the returned function starts a fresh pass.
    max_rows stops the stream after that many items (None = whole file).
    """
    columns = ["White", "Black"] if column == PLAYER else [column]

    def gen():
        remaining = max_rows
        for batch in pq.ParquetFile(path).iter_batches(batch_size=batch_size, columns=columns):
            items = _batch_items(batch, column)
            if remaining is not None:
                items = items[:remaining]
                remaining -= len(items)
            yield from items
            if remaining is not None and remaining <= 0:
                return
    return gen


def memory_stream(path, column, max_rows=None):
    return list(disk_stream(path, column, max_rows)())
