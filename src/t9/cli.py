"""Helpers shared by the experiment scripts: config overrides and stream loading."""
import argparse
import time

from .stream import disk_stream, memory_stream


def _to_bool(text):
    return text.lower() in ("1", "true", "yes")


def _row_counts(values):
    """['100,200', '300'] -> [100, 200, 300]; underscores are allowed (1_000)."""
    return [int(part) for text in values for part in text.split(",") if part.strip()]


def load_config(base_config):
    """Return `base_config` with any `--key value` command-line overrides applied.

    One flag is generated per simple config entry (numbers, strings, booleans),
    e.g. `max_rows` becomes `--max-rows`. Lists and dicts can only be edited in
    configs/experiment.py. The value type is taken from the default, so
    `--repeats 5` arrives as an int and `--run-spark true` as a bool.

    `--max-rows` also accepts several sizes (`--max-rows 680000 1700000` or
    `--max-rows 680000,1700000`); cfg["max_rows"] is then a list. Only
    compare_algorithms.py handles a list (one scalability run per size).
    """
    parser = argparse.ArgumentParser()
    for key, default in base_config.items():
        if isinstance(default, (dict, list)):
            continue
        if key == "max_rows":
            parser.add_argument("--max-rows", dest=key, nargs="+", default=default)
            continue
        if default is None:
            value_type = str          # e.g. memory_limit_bytes, converted by the caller
        elif isinstance(default, bool):
            value_type = _to_bool     # bool("false") would be True, so parse the text
        else:
            value_type = type(default)
        parser.add_argument(f"--{key.replace('_', '-')}", dest=key, type=value_type,
                            default=default)
    cfg = {**base_config, **vars(parser.parse_args())}

    if isinstance(cfg["max_rows"], list):   # given on the command line
        sizes = _row_counts(cfg["max_rows"])
        cfg["max_rows"] = sizes[0] if len(sizes) == 1 else sizes

    if cfg["memory_limit_bytes"] is not None:
        cfg["memory_limit_bytes"] = int(cfg["memory_limit_bytes"])
    return cfg


def open_stream(cfg):
    """Build the stream described by cfg. Returns (stream, io_seconds).

    "memory": the whole column is loaded into a list first (loading is not timed).
    "disk":   a callable that yields items one at a time from the parquet file.
              io_seconds is the time of one read-only pass, which can be
              subtracted from algorithm timings to get the pure update cost.
    """
    from .measure import time_iteration

    max_rows = cfg["max_rows"] or None   # 0 in the config means "the whole stream"
    mode = cfg["stream_mode"]

    if mode == "memory":
        start = time.perf_counter()
        stream = memory_stream(cfg["stream_path"], cfg["column"], max_rows)
        print(f"Loaded {len(stream):,} items in {time.perf_counter() - start:.1f}s (not timed)")
        return stream, None

    if mode == "disk":
        stream = disk_stream(cfg["stream_path"], cfg["column"], max_rows)
        io_seconds, _ = time_iteration(stream)
        print(f"Read-only pass over the stream: {io_seconds:.3f}s (I/O baseline)")
        return stream, io_seconds

    raise ValueError("stream_mode must be 'disk' or 'memory'")
