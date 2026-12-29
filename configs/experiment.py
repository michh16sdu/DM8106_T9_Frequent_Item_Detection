"""All experiment settings in one place. Edit here, or override on the command line."""

CONFIG = {
    # --- data ---
    "csv_path": "data/chess_games.csv",  # relative to the repo root (made by data/download_dataset.py)
    # Columns kept by prepare_stream.py. "Player" is not stored: it is built from White + Black.
    "prepare_columns": ["Opening", "ECO", "Event", "WhiteElo", "White", "Black"],
    "stream_path": "data/chess_sorted.parquet",  # time-sorted stream (made by prepare_stream.py)
    "column": "Opening",          # column whose values form the stream
    "max_rows": 0,                # prefix of the stream to use (0 = whole stream)
    "stream_mode": "disk",        # "disk": read item by item, never stored | "memory": load all first

    # --- algorithm ---
    "algorithm": "exact",         # algorithm for run_experiment.py (see t9.algorithms.make_factory)
    "memory_limit_bytes": None,   # budget in bytes for approximate methods (ignored by "exact")
    "algorithm_options": {"depth": 4, "candidates": 100},  # sketches: rows d, top-k candidates k'

    # --- compare_algorithms.py: sweep over these ---
    "algorithms": ["exact", "misra_gries", "space_saving", "count_sketch",
                   "reservoir", "ds_frequent", "ds_count_min"],
    # "pp_heavy_hitters" is left out: pure Python at ~70k items/s (about 3x slower than our Count
    # Sketch), too slow for the larger columns. It was run on Opening only, to document this.
    "budgets_bytes": [64, 128, 256, 512, 1_024, 2_048, 4_096, 16_384, 65_536],
    # Larger budgets for the columns whose exact counter does not fit in 64 KiB (exact needs
    # 16 B per distinct value: Event ~135 KB, Player ~1.5 MB). Opening gets a single extra
    # point to show that exact is best once the memory is available.
    "extra_budgets_bytes": {
        "Opening": [131_072],
        "Event": [262_144],
        "Player": [262_144, 1_048_576, 2_097_152],
    },
    # Short budget lists for scalability runs (--max-rows), where the full sweep is too slow.
    # They span "too small", "borderline" and "exact fits" for each column.
    "scalability_budgets_bytes": {
        "Opening": [1_024, 4_096, 16_384, 65_536],
        "Player": [16_384, 65_536, 262_144, 1_048_576, 2_097_152],
    },
    "run_spark": False,           # also run Spark freqItems / countMinSketch (JVM, slow start)
    "profile": False,             # also write a cProfile report per run (results/profiles/)

    # --- evaluation ---
    "top_k": 10,
    "repeats": 3,                 # timed passes; randomised algorithms use seed + pass index
    "measure_memory": True,       # extra tracemalloc/RSS pass
    "seed": 0,                    # first seed; repeat i uses seed + i (reproducible)

    # --- output ---
    "results_path": "results/runs.jsonl",
}
