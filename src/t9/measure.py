"""Performance measurement: time, throughput, and memory of a one-pass run.

Timing and memory are measured in SEPARATE passes because tracemalloc slows
Python code down by a large factor and would distort the timing.

  timed pass   : perf_counter / process_time, no tracing  -> time, throughput
  memory pass  : tracemalloc peak (Python allocations) and sampled process RSS
                 peak (includes the interpreter and the loaded stream, so use
                 the delta over the baseline taken before the algorithm runs)

The stream is either
  * a sequence held in memory (list / numpy array; with chunked=True a list of
    chunks) - data loading is then excluded from the timing, or
  * a zero-argument callable returning a fresh iterator (e.g. a generator that
    reads the data from disk). Items are then pulled one at a time during the
    pass and never kept, so the timing includes the read cost; measure that
    separately with `time_iteration` and subtract it.
"""
import threading
import time
import tracemalloc
from dataclasses import asdict, dataclass, field

import psutil

from .budget import check_budget


@dataclass
class RunResult:
    algorithm: str
    n_items: int
    wall_s: float | None = None
    cpu_s: float | None = None
    throughput_items_s: float | None = None
    model_size_bytes: int | None = None
    budget_bytes: int | None = None
    tracemalloc_peak_bytes: int | None = None
    rss_baseline_bytes: int | None = None
    rss_peak_bytes: int | None = None
    rss_peak_delta_bytes: int | None = None
    extra: dict = field(default_factory=dict)

    def to_dict(self):
        d = asdict(self)
        d.update(d.pop("extra"))
        return d


class Timer:
    """Context manager measuring wall-clock and CPU time."""

    def __enter__(self):
        self._wall = time.perf_counter()
        self._cpu = time.process_time()
        return self

    def __exit__(self, *exc):
        self.wall_s = time.perf_counter() - self._wall
        self.cpu_s = time.process_time() - self._cpu


class RssSampler:
    """Samples process RSS in a background thread and keeps the peak."""

    def __init__(self, interval_s=0.005):
        self._proc = psutil.Process()
        self._interval = interval_s
        self._stop = threading.Event()
        self.baseline = self._proc.memory_info().rss
        self.peak = self.baseline

    def _run(self):
        while not self._stop.is_set():
            self.peak = max(self.peak, self._proc.memory_info().rss)
            self._stop.wait(self._interval)

    def __enter__(self):
        self.baseline = self.peak = self._proc.memory_info().rss
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._thread.join()
        self.peak = max(self.peak, self._proc.memory_info().rss)


def _open(stream):
    """In-memory sequence -> itself; callable -> a fresh one-shot iterator."""
    return stream() if callable(stream) else stream


def _feed(algo, stream, chunked):
    """Feed the whole stream to algo in one pass; returns the number of items."""
    n = 0
    if chunked:
        for chunk in _open(stream):
            algo.update_batch(chunk)
            n += len(chunk)
    else:
        update = algo.update
        for item in _open(stream):
            update(item)
            n += 1
    return n


def time_iteration(stream, *, chunked=False):
    """Time one pass that only reads the stream (no algorithm): the I/O baseline."""
    with Timer() as t:
        n = 0
        for x in _open(stream):
            n += len(x) if chunked else 1
    return t.wall_s, n


def run_timed(factory, stream, *, chunked=False, budget_bytes=None, name=None):
    """One pass without tracing. Returns (algorithm, RunResult)."""
    algo = factory()
    with Timer() as t:
        n = _feed(algo, stream, chunked)
    size = algo.size_bytes()
    if budget_bytes is not None:
        check_budget(size, budget_bytes)
    return algo, RunResult(
        algorithm=name or algo.name, n_items=n, wall_s=t.wall_s, cpu_s=t.cpu_s,
        throughput_items_s=n / t.wall_s if t.wall_s > 0 else float("inf"),
        model_size_bytes=size, budget_bytes=budget_bytes)


def run_memory(factory, stream, *, chunked=False, name=None):
    """One pass measuring tracemalloc peak and RSS peak. Do not use for timing."""
    import gc
    gc.collect()
    with RssSampler() as rss:
        tracemalloc.start()
        tracemalloc.reset_peak()
        try:
            algo = factory()
            n = _feed(algo, stream, chunked)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
    return algo, RunResult(
        algorithm=name or algo.name, n_items=n,
        model_size_bytes=algo.size_bytes(), tracemalloc_peak_bytes=peak,
        rss_baseline_bytes=rss.baseline, rss_peak_bytes=rss.peak,
        rss_peak_delta_bytes=rss.peak - rss.baseline)


def run_profile(factory, stream, *, chunked=False, top_n=15, out_path=None):
    """One pass under cProfile: where does the time go? Do not use for timing.

    cProfile adds large per-call overhead, so it runs as its own pass. Returns
    the pstats report (top_n functions by cumulative time) as text.
    """
    import cProfile
    import io
    import pstats
    algo = factory()
    prof = cProfile.Profile()
    prof.enable()
    try:
        _feed(algo, stream, chunked)
    finally:
        prof.disable()
    buf = io.StringIO()
    pstats.Stats(prof, stream=buf).sort_stats("cumulative").print_stats(top_n)
    text = buf.getvalue()
    if out_path:
        from pathlib import Path
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(text, encoding="utf-8")
    return text


def measure(factory, stream, *, chunked=False, budget_bytes=None, name=None,
            repeats=1, memory=True, on_pass=None):
    """Full measurement: `repeats` timed passes plus one memory pass.

    Returns (algorithm from the last timed pass, list of RunResult).
    Timed results hold time/throughput; the memory pass is merged into the last
    result so each repeat row stays one flat record.

    A factory marked `seeded` (see make_factory) is called with the repeat index,
    so every repeat gets its own seed. on_pass(algo, result) is called after each
    timed pass, e.g. to score the quality of every seed.
    """
    seeded = getattr(factory, "seeded", False)

    def build_for(repeat):
        return (lambda: factory(repeat)) if seeded else factory

    # Step 1: timed passes, with no tracing so the numbers are not distorted.
    results = []
    algo = None
    for repeat in range(repeats):
        algo, res = run_timed(build_for(repeat), stream, chunked=chunked,
                              budget_bytes=budget_bytes, name=name)
        results.append(res)
        if on_pass:
            on_pass(algo, res)

    # Step 2: one extra pass under tracemalloc/RSS; only its memory fields are kept.
    if memory:
        _, mem = run_memory(build_for(0), stream, chunked=chunked, name=name)
        last = results[-1]
        last.tracemalloc_peak_bytes = mem.tracemalloc_peak_bytes
        last.rss_baseline_bytes = mem.rss_baseline_bytes
        last.rss_peak_bytes = mem.rss_peak_bytes
        last.rss_peak_delta_bytes = mem.rss_peak_delta_bytes
    return algo, results
