"""Compare all algorithms in configs/experiment.py at several memory budgets.

    python scripts/compare_algorithms.py
    python scripts/compare_algorithms.py --max-rows 200000 --repeats 1 --column ECO
    python scripts/compare_algorithms.py --run-spark true --profile true
    python scripts/compare_algorithms.py --column Player --max-rows 680000 1700000 3400000

With --max-rows the run is a scalability run: it uses `scalability_budgets_bytes`
and appends to results/scalability.jsonl (scripts/scalability_report.py plots it),
one run per size, leaving results/compare.jsonl untouched.

Ground truth is the exact baseline over the same stream prefix. Per-update
algorithms read the stream from memory (loading excluded from timing); Spark
algorithms are batch jobs over the parquet file and include reading it.
Prints a markdown table and appends raw rows to results/compare.jsonl
(scripts/report.py turns that file into tables and plots).
"""
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from configs.experiment import CONFIG  # noqa: E402
from t9.algorithms import make_factory  # noqa: E402
from t9.budget import BudgetError, params_for_budget  # noqa: E402
from t9.cli import load_config  # noqa: E402
from t9.measure import measure, run_profile  # noqa: E402
from t9.metrics import precision_at_k, recall_at_k, relative_count_error  # noqa: E402
from t9.results import ResultLog  # noqa: E402
from t9.stream import PLAYER, memory_stream  # noqa: E402

CMS_CELL_BYTES = 4   # Spark's Count-Min sketch uses 4-byte cells
WARMUP_BUDGET = 4096


def make_row(cfg, stream, distinct, name, budget, params, wall_s,
             reported=None, truth=None, model_bytes=None, tracemalloc_peak=None,
             precision=None, recall=None, rel_err=None):
    """One result row. Quality metrics are computed from `reported` unless given."""
    k = cfg["top_k"]
    if reported is not None:
        precision = precision_at_k(reported, truth, k)
        recall = recall_at_k(reported, truth, k)
        rel_err = relative_count_error(reported, truth, k)
    return {"algorithm": name, "budget": budget, "params": params,
            "precision": precision, "recall": recall, "rel_err": rel_err,
            "wall_s": wall_s, "items_s": len(stream) / wall_s,
            "model_bytes": model_bytes, "tracemalloc": tracemalloc_peak,
            "column": cfg["column"], "n": len(stream), "distinct": distinct}


def compute_ground_truth(stream):
    """Exact counts for the whole stream: [(item, count)] sorted by count, descending."""
    algo, results = measure(make_factory("exact"), stream, repeats=1, memory=False)
    return algo.topk(len(algo.counts)), results[0]


def budgets_for(cfg):
    """Budgets to sweep for cfg's column.

    A full-stream run uses the shared list plus the column's extra larger budgets.
    A prefix run (max_rows set) uses the short scalability list instead, if there
    is one for the column, since the full sweep at every size would take too long.
    """
    if cfg["max_rows"] and cfg["column"] in cfg["scalability_budgets_bytes"]:
        return cfg["scalability_budgets_bytes"][cfg["column"]]
    return cfg["budgets_bytes"] + cfg["extra_budgets_bytes"].get(cfg["column"], [])


def record_failure(log, cfg, name, budget, error):
    """A failed run is logged and skipped so it cannot abort the rest of the sweep."""
    print(f"FAILED {name} @ {budget} B: {type(error).__name__}: {error}", flush=True)
    log.write({"_error": f"{type(error).__name__}: {error}", "algorithm": name,
               "budget": budget, "column": cfg["column"]})


def run_one(cfg, stream, truth, distinct, name, budget, factory, params):
    """Measure one algorithm at one budget; quality is scored for every repeat's seed."""
    scores = []

    def score_pass(algo, _result):
        top = algo.topk(cfg["top_k"])
        scores.append((precision_at_k(top, truth, cfg["top_k"]),
                       recall_at_k(top, truth, cfg["top_k"]),
                       relative_count_error(top, truth, cfg["top_k"])))

    _, results = measure(factory, stream, repeats=cfg["repeats"],
                         memory=cfg["measure_memory"], budget_bytes=budget,
                         name=name, on_pass=score_pass)
    precisions, recalls, errors = zip(*scores)
    row = make_row(cfg, stream, distinct, name, budget, params,
                   statistics.mean(r.wall_s for r in results),
                   model_bytes=results[-1].model_size_bytes,
                   tracemalloc_peak=results[-1].tracemalloc_peak_bytes,
                   precision=statistics.mean(precisions),
                   recall=statistics.mean(recalls), rel_err=statistics.mean(errors))
    row["recall_std"] = statistics.pstdev(recalls)
    row["rel_err_std"] = statistics.pstdev(errors)
    row["seeds"] = len(scores)
    return row


def run_per_update_algorithms(cfg, stream, truth, distinct, log):
    """Every algorithm x budget in the config, run one item at a time."""
    rows = []
    for name in cfg["algorithms"]:
        if name == "exact":
            continue   # the exact baseline row is added separately
        for budget in budgets_for(cfg):
            options = cfg["algorithm_options"]
            try:
                factory = make_factory(name, budget, options, cfg["seed"])
                params = params_for_budget(name, budget, **options).values
            except BudgetError as e:
                print(f"skip {name} @ {budget} B: {e}")   # budget too small for this method
                continue

            try:
                row = run_one(cfg, stream, truth, distinct, name, budget, factory, params)
                if cfg["profile"]:
                    run_profile(factory, stream,
                                out_path=f"results/profiles/{name}_{budget}.txt")
            except Exception as e:   # one failing run must not abort the whole sweep
                record_failure(log, cfg, name, budget, e)
                continue
            rows.append(row)
            log.write(row)
            print(f"done {name} @ {budget} B", flush=True)
    return rows


def spark_dataframe(spark, cfg):
    """The stream column as a Spark DataFrame (Spark ignores the stream order)."""
    raw = spark.read.parquet(cfg["stream_path"])
    if cfg["column"] == PLAYER:
        names = [raw.select(raw[side].alias(PLAYER)) for side in ("White", "Black")]
        df = names[0].union(names[1])
    else:
        df = raw.select(cfg["column"])
    if cfg["max_rows"]:
        df = df.limit(cfg["max_rows"])
    return df


def run_spark_algorithms(cfg, stream, truth, distinct, log):
    """Spark's freqItems and Count-Min (re-ranking freqItems candidates), per budget."""
    from t9.spark_runners import get_spark, spark_count_min_rerank, spark_freq_items

    column, k = cfg["column"], cfg["top_k"]
    true_top_items = {item for item, _ in truth[:k]}
    depth = cfg["algorithm_options"]["depth"]
    rows = []

    spark = get_spark()
    df = spark_dataframe(spark, cfg)
    spark_freq_items(df, column, WARMUP_BUDGET)   # warm-up: JVM start and file cache

    for budget in budgets_for(cfg):
        # freqItems returns an unordered candidate set without counts, so it can only
        # be scored by set overlap: precision over all candidates, recall over the top-k.
        candidates, seconds = spark_freq_items(df, column, budget)
        rows.append(make_row(
            cfg, stream, distinct, "spark_freqItems", budget,
            {"candidates_returned": len(candidates)}, seconds,
            precision=precision_at_k([(c, 0) for c in candidates], truth, len(candidates)),
            recall=len(true_top_items & set(candidates)) / k))

        # Count-Min gives counts, so the candidates can be ranked and scored like the rest.
        width = max(budget // (CMS_CELL_BYTES * depth), 16)
        ranked, seconds = spark_count_min_rerank(df, column, candidates, depth=depth,
                                                 width=width, seed=cfg["seed"])
        rows.append(make_row(
            cfg, stream, distinct, "spark_cms_rerank", budget,
            {"candidates_reranked": len(candidates)}, seconds, reported=ranked, truth=truth))

        for row in rows[-2:]:
            log.write(row)
        print(f"done spark @ {budget} B", flush=True)

    spark.stop()
    return rows


def format_bytes(n):
    if n is None:
        return "-"
    return f"{n / 1024:,.0f} KiB" if n >= 1024 else f"{n} B"


def format_number(value, digits=3):
    return "-" if value is None else f"{value:.{digits}f}"


def print_table(cfg, stream, distinct, rows):
    print(f"\nColumn {cfg['column']}, N = {len(stream):,}, distinct = {distinct:,}, "
          f"top-{cfg['top_k']} quality vs exact\n")
    print("| Algorithm | Budget | Params | Precision@k | Recall@k | Rel. count err | "
          "Wall s | Items/s | Model size | tracemalloc peak |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['algorithm']} | {format_bytes(r['budget'])} | {r['params']} | "
              f"{format_number(r['precision'])} | {format_number(r['recall'])} | "
              f"{format_number(r['rel_err'])} | {r['wall_s']:.2f} | {r['items_s']:,.0f} | "
              f"{format_bytes(r['model_bytes'])} | {format_bytes(r['tracemalloc'])} |")


def run_comparison(cfg, results_path):
    """One full comparison (ground truth, all algorithms, optional Spark) on cfg's stream."""
    stream = memory_stream(cfg["stream_path"], cfg["column"], cfg["max_rows"] or None)
    print(f"Stream: column {cfg['column']}, N = {len(stream):,}, k = {cfg['top_k']}\n")

    # Step 1: exact counts over the same stream are the ground truth for quality.
    truth, exact_result = compute_ground_truth(stream)
    distinct = len(truth)
    log = ResultLog(results_path, "compare", cfg)

    exact_row = make_row(cfg, stream, distinct, "exact", None, "-", exact_result.wall_s,
                         reported=truth[:cfg["top_k"]], truth=truth,
                         model_bytes=exact_result.model_size_bytes)
    log.write(exact_row)
    rows = [exact_row]

    # Step 2: every approximate algorithm at every memory budget.
    rows += run_per_update_algorithms(cfg, stream, truth, distinct, log)

    # Step 3 (optional): Spark's built-in batch algorithms.
    if cfg["run_spark"]:
        try:
            rows += run_spark_algorithms(cfg, stream, truth, distinct, log)
        except Exception as e:
            record_failure(log, cfg, "spark", None, e)

    print_table(cfg, stream, distinct, rows)


def main():
    cfg = load_config(CONFIG)
    max_rows = cfg["max_rows"]
    if not max_rows:
        run_comparison(cfg, "results/compare.jsonl")   # the default: the whole stream
        return

    # A prefix (or several) is a scalability run: its own file and its own budget list,
    # so the main results in compare.jsonl are never overwritten.
    for n in (max_rows if isinstance(max_rows, list) else [max_rows]):
        run_comparison({**cfg, "max_rows": n}, "results/scalability.jsonl")


if __name__ == "__main__":
    main()
