# DM8106_T9_Frequent_Item_Detection

Frequent-item (top-k) detection in a data stream. We compare counter-based algorithms
(Misra–Gries, Space-Saving, reservoir sampling) with sketch-based ones (Count Sketch,
Count-Min) and Spark's built-in approximate algorithms, at **equal memory budgets**, on a
real, time-ordered stream: the games of the Lichess chess dataset. An exact dictionary count
is the baseline. All commands below are run from the project root.

## Getting started

### 1. Install

Python 3.11 is used.

```
pip install -r requirements.txt
```

The Spark runners also need a JDK (we use JDK 27). If `JAVA_HOME` is not set,
`t9/spark_runners.py` falls back to `C:\Program Files\Java\jdk-27.0.1.1`; change
`DEFAULT_JAVA_HOME` there if your JDK is elsewhere. Spark is only started when it is enabled
(`run_spark`).

### 2. Configure

Every setting lives in `configs/experiment.py` (the `CONFIG` dictionary). Edit the file, or
override any simple (number, text, true/false) entry on the command line, e.g.
`--max-rows 100000` or `--run-spark true`. Lists and dictionaries can only be edited in the file.

| Setting | Meaning |
|---|---|
| `csv_path` | Raw Lichess CSV, relative to the repo root. Create it with `python data/download_dataset.py`. |
| `prepare_columns` | Columns kept when building the stream file. |
| `stream_path` | Time-sorted parquet stream built by `prepare_stream.py`. |
| `column` | Column whose values form the stream: `Opening`, `ECO`, `Event`, `WhiteElo`, `White`, `Black`, or `Player` (White and Black of every game, in order). |
| `max_rows` | Use only this many stream items (0 = whole stream). Handy for quick tests. |
| `stream_mode` | `disk`: read the parquet file item by item, nothing is kept. `memory`: load the column into a list first (removes I/O from the timing). |
| `algorithm` | Algorithm for `run_experiment.py`: `exact`, `misra_gries`, `space_saving`, `count_sketch`, `reservoir`, `ds_frequent`, `ds_count_min`, `pp_heavy_hitters`. |
| `memory_limit_bytes` | Memory budget of the approximation algorithm (ignored by `exact`). |
| `algorithm_options` | Sketch settings: `depth` (rows) and `candidates` (size of the top-k candidate heap). |
| `algorithms`, `budgets_bytes`, `extra_budgets_bytes`, `scalability_budgets_bytes` | The algorithms and budgets that `compare_algorithms.py` sweeps over; the extra budgets (per column) are added for columns whose exact counter needs more memory. `scalability_budgets_bytes` is the short per-column list used instead when `--max-rows` is given. |
| `run_spark` | Also run Spark `freqItems` and `countMinSketch` (slow JVM start-up). |
| `profile` | Also write a cProfile report for each run. |
| `top_k` | k of the top-k task. |
| `repeats` | Number of timed passes. Each pass of a randomised algorithm uses its own seed (`seed` + pass index); quality is averaged over the passes (std in `recall_std`, `rel_err_std`). |
| `measure_memory` | Add an extra pass that measures memory (tracemalloc and process RSS). |
| `seed` | First seed; repeat i uses `seed + i`, so runs are reproducible. |
| `results_path` | Where `run_experiment.py` appends its results. |

### 3. Run

```
python data/download_dataset.py         # once: download the raw CSV to data/chess_games.csv
python scripts/prepare_stream.py        # once: CSV -> data/chess_sorted.parquet (sorted by time)
python -m pytest -q                     # optional: run the tests

# one algorithm, one budget
python scripts/run_experiment.py --algorithm misra_gries --memory-limit-bytes 16384

# sweep all algorithms x budgets on one column (Spark optional); run once per column
python scripts/compare_algorithms.py --column Opening --run-spark true
python scripts/compare_algorithms.py --column Event

# Generate tables and figures from the saved comparison runs
python scripts/report.py

# Scalability: the same sweep on prefixes of the stream (own results file and budget list)
python scripts/compare_algorithms.py --column Player --max-rows 680000 1700000 3400000
python scripts/scalability_report.py

# Plot for which columns have a skewed (Zipf-like) distribution
python scripts/analyze_columns.py
```

`compare_algorithms.py` appends to `results/compare.jsonl`, so run it once per column and
then run `report.py` once; the report uses the latest run of each column. A full run with over 3.4M items takes roughly 30-40 minutes per column (without spark and pp_heavy_hitters), `Player` with 6.8M items being the slowest. A full sweep comparison including the memory tracking pass (without spark and pp_heavy_hitters) will take somewhere around 150 minutes depending on the specs, Leaving out the memory pass should save a lot of time if the tracemalloc output isn't needed.


## Outputs

| Output | Produced by | Content |
|---|---|---|
| Console summary | `run_experiment.py` | Throughput, timing, memory and the reported top-k next to the exact top-k. |
| `results/runs.jsonl` | `run_experiment.py` | One record per run: config, environment info (Python, library and OS versions, CPU) and all measurements. |
| `results/profiles/*.txt` | `run_experiment.py` / `compare_algorithms.py` with `profile` on | cProfile report of the update loop, one file per run. |
| Console table | `compare_algorithms.py` | Markdown table of every algorithm × budget. |
| `results/compare.jsonl` | `compare_algorithms.py` | One run header (config, environment) followed by one row per algorithm × budget. |
| `results/scalability.jsonl` | `compare_algorithms.py --max-rows ...` | Same rows as `compare.jsonl`, one run per stream length, using `scalability_budgets_bytes`. The default full-stream run never writes here. |
| `results/figures/scalability_<column>.png` | `scalability_report.py` | Recall@k, throughput and modeled memory against stream length N, one panel column per budget. The full-stream run from `compare.jsonl` is the largest N. |
| `results/report.md` | `report.py` | Per column: a full table and pivot tables of recall@k, relative count error and throughput by budget. |
| `results/figures/quality.png` | `report.py` | Grid with one panel per column: recall@k (top row) and count accuracy, 1 − relative error (bottom row), against memory budget. Up is better. A dotted vertical line marks the budget from which the exact counter fits in memory. |
| `results/figures/throughput.png` | `report.py` | Items per second against budget, one panel per column. The exact baseline is drawn as a dotted line only from the budget at which it fits in memory. |
| `results/column_analysis.md` | `analyze_columns.py` | Per column: number of distinct values, top-1 and top-k share, fitted Zipf exponent and normalised entropy. |
| `results/figures/column_panels.png` | `analyze_columns.py` | Rank (x) against occurrences (y) for every column, to show which have a meaningful top-k. |
| `results/column_counts.json` | `analyze_columns.py` | Cache of the value counts, so the 7 GB CSV is only scanned once. |

Measured for every row of a comparison:

- **Quality** (against the exact top-k): precision@k, recall@k and relative count error of the reported top-k.
- **Time:** wall seconds and items per second of the update loop.
- **Memory:** the model size from the byte model (the budget), the tracemalloc peak and the process RSS.

## Project structure

```
configs/experiment.py        all settings (CONFIG)
scripts/
  prepare_stream.py          raw CSV -> time-sorted parquet stream
  run_experiment.py          one algorithm, one budget: measure and save
  compare_algorithms.py      sweep algorithms x budgets (optionally with Spark)
  report.py                  comparison results -> report.md + figures
  scalability_report.py      prefix runs (scalability.jsonl) -> scalability_<column>.png
  analyze_columns.py         skew / Zipf analysis of the CSV columns
src/t9/
  stream.py                  stream sources (disk and memory), incl. the derived Player column (White + Black)
  budget.py                  byte model: memory budget -> algorithm parameters
  algorithms/                the algorithms (below)
  spark_runners.py           Spark freqItems and Count-Min (batch jobs)
  measure.py                 timing, memory and cProfile measurement
  metrics.py                 precision@k, recall@k, relative count error
  results.py                 append-only JSON-lines result log
  env_info.py                records the Python / library / machine versions
  cli.py                     command-line overrides and stream opening shared by the scripts
tests/                       pytest tests
data/                        generated parquet stream
results/                     generated reports, figures and raw result files
plan.md                      project plan
```

### Algorithms (`src/t9/algorithms/`)

Every algorithm has the same interface (`base.py`): `update(item)` for each stream item and
`topk(k)` returning the k most frequent items with their estimated counts, and `size_bytes()` reporting its size under the byte model.

| Module | Algorithm | Origin |
|---|---|---|
| `exact.py` | Exact dictionary count (baseline) | own |
| `misra_gries.py` | Misra–Gries counter summary | own |
| `space_saving.py` | Space-Saving (min-heap of counters) | own |
| `count_sketch.py` | Count Sketch + top-k candidate set | own |
| `reservoir.py` | Reservoir sampling | own |
| `candidates.py` | `CandidateSet`: bounded set of the best sketch estimates, since a sketch cannot list items | own |
| `library_algorithms.py` | `ds_frequent` (frequent-items sketch), `ds_count_min` (Count-Min + candidate set) | Apache DataSketches library |
| `library_algorithms.py` | `pp_heavy_hitters` (Count-Min + top-k list; run on Opening only, since it is too slow for the larger columns) | pyprobables library |
| `__init__.py` | `make_factory`: builds an algorithm from its name, a budget and the options | |

`ds_frequent` and our own `misra_gries` are the same family (counter summaries) but not
identical, so their results differ. DataSketches purges its hash map by the median count
instead of decrementing by one, rounds the map size down to a power of two and only fills it to
75%, so at the same byte budget it keeps fewer counters (48 instead of 64 at 1 KiB), but it
reports upper-bound estimates, which gives more accurate counts.

Spark's `freqItems` and `countMinSketch` are in `spark_runners.py`. They process a whole
DataFrame at once instead of item by item (Spark has no per-item top-k operator), so they are
reported but are not directly comparable in time.

### Memory budget (`budget.py`)

All methods are compared at the same number of bytes. `params_for_budget` converts a budget
into algorithm parameters using a fixed byte model (item id 8 B, count 8 B, sketch cell 4 B,
and so on), so an algorithm can never exceed its budget. Budgets that are too small for a
method (e.g. below 128 B for `ds_frequent`) raise `BudgetError` and the run is skipped.

### Measurement (`measure.py`, `metrics.py`)

- `measure` runs the separate passes: timing (repeated `repeats` times), memory (tracemalloc
  and process RSS sampling) and optionally cProfile, so one measurement never distorts another.
  In disk mode it also times plain reading of the stream, as an I/O baseline.
- `metrics.py` scores the reported top-k against the exact top-k.
- `results.py` and `env_info.py` store every run together with its configuration and
  environment, so results can be reproduced.

### Reporting and analysis (`scripts/`)

- `compare_algorithms.py` produces the raw rows; `report.py` only reads them, so tables and
  figures can be regenerated without repeating the experiments.
- `analyze_columns.py` is used to pick columns where a top-k is meaningful (steep rank–frequency
  curve, as for Zipf's law) as opposed to near-uniform ones.

### Tests (`tests/`)

Run with `python -m pytest -q`.

- `test_algorithms.py`: Misra–Gries, Space-Saving, `CandidateSet` and Count Sketch seeding.
- `test_budget.py`: that the budget-to-parameter conversion never exceeds the budget.
- `test_measure.py`: the measurement helpers, the metrics and the result log.

## Open decisions

- **Spark (on hold).** Count-Min is already covered by `ds_count_min` and `pp_heavy_hitters`, so
  Spark only adds `freqItems`. It is a batch job on a DataFrame (no per-item processing, no
  counts, JVM start-up, and its time includes reading the parquet file), so it cannot be compared
  fairly in speed with the per-update algorithms. Options to revisit: drop Spark entirely, or make
  it fairer by caching the DataFrame and timing only the aggregation, plus feeding Spark's
  mergeable Count-Min micro-batches. For now the Spark code stays in the project, switched off
  by default (`run_spark: False`).

## Feedback from Ninh on Project Description
For task, I think you should consider top-k (the top-k frequent items) or heavy hitter (item frequency > threshold). One of these tasks should be enough for the project. Why? It would help you to narrow down the search for algorithms to test.
It is nice to have drift, or estimate frequency... However, in principle we could not estimate f(x) for any x with limited memory, so we would not care much the item with low f(x). This is the reason we consider top-k or heavy hitter in data stream.
When you narrow down the task, and the corresponding research questions, then you can refine the project objectives...
Libraries are great, you might select one of them ;-)
So far, you have counter-based (reservoir sampling, MisraGries, Space-Saving) vs sketch-based. They are all good to answer your questions.
For dataset: you might consider the dataset has skew frequency distribution, otherwise, it will be difficult to achieve high accuracy.
