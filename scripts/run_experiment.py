"""Run one experiment as defined in configs/experiment.py.

    python scripts/prepare_stream.py        # once: time-sorted parquet stream
    python scripts/run_experiment.py
    python scripts/run_experiment.py --column ECO --max-rows 0 --stream-mode memory

Any simple CONFIG key can be overridden with --key value (see configs/experiment.py).

stream_mode "disk":   items are read from parquet one at a time during the pass
                      and never stored (true stream). Timing includes reading;
                      the read-only baseline is measured and reported as io_s.
stream_mode "memory": the whole column is loaded first, loading is not timed.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from configs.experiment import CONFIG  # noqa: E402
from t9.algorithms import make_factory  # noqa: E402
from t9.cli import load_config, open_stream  # noqa: E402
from t9.measure import measure, run_profile  # noqa: E402
from t9.results import ResultLog  # noqa: E402


def save_results(cfg, results, io_s):
    """Append one JSON row per timed repeat to the results file."""
    log = ResultLog(cfg["results_path"], "single_run", cfg)
    for result in results:
        row = result.to_dict()
        row["column"] = cfg["column"]
        row["stream_mode"] = cfg["stream_mode"]
        row["io_s"] = io_s
        # In disk mode the pure algorithm time is the wall time minus the read time.
        row["update_s"] = None if io_s is None else result.wall_s - io_s
        log.write(row)


def print_summary(cfg, algo, results, io_s):
    print(f"\nN = {results[-1].n_items:,}")

    for i, r in enumerate(results):
        line = (f"run {i}: wall {r.wall_s:.3f}s  cpu {r.cpu_s:.3f}s  "
                f"{r.throughput_items_s:,.0f} items/s")
        if io_s is not None:
            line += f"  (minus I/O: {r.wall_s - io_s:.3f}s)"
        print(line)

    # Memory figures are attached to the last repeat only (one extra memory pass).
    last = results[-1]
    print(f"model size: {last.model_size_bytes:,} B")
    if last.tracemalloc_peak_bytes is not None:
        print(f"tracemalloc peak: {last.tracemalloc_peak_bytes:,} B   "
              f"RSS delta: {last.rss_peak_delta_bytes:,} B")

    print(f"\nTop {cfg['top_k']} {cfg['column']}:")
    for item, count in algo.topk(cfg["top_k"]):
        print(f"  {count:>10,}  {item}")


def main():
    cfg = load_config(CONFIG)
    print(f"Config: {cfg}")

    stream, io_s = open_stream(cfg)

    factory = make_factory(cfg["algorithm"], cfg["memory_limit_bytes"],
                           cfg["algorithm_options"], cfg["seed"])

    # Timed passes (`repeats` times) plus one separate memory pass.
    algo, results = measure(factory, stream, repeats=cfg["repeats"],
                            memory=cfg["measure_memory"], name=cfg["algorithm"])

    # Optional cProfile pass: shows where the time goes. Never used for timing.
    if cfg["profile"]:
        profile_path = f"results/profiles/{cfg['algorithm']}_{cfg['column']}.txt"
        print(run_profile(factory, stream, out_path=profile_path))

    save_results(cfg, results, io_s)
    print_summary(cfg, algo, results, io_s)
    print(f"\nResults appended to {cfg['results_path']}")


if __name__ == "__main__":
    main()
