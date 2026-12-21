"""Turn results/compare.jsonl into markdown tables and two figures.

    python scripts/report.py [results/compare.jsonl]

Each run of compare_algorithms.py covers one column. The file may hold runs of
several columns; the latest run of every column is used.

Writes results/report.md and two figures in results/figures/:
  quality.png     recall@k (top row) and count accuracy, 1 - relative count error (bottom
                  row), against memory budget, one panel column per stream column
  throughput.png  items/second against budget, one panel per stream column
Both mark the budget from which the exact counter fits in memory (dotted vertical line).
Reads only the saved rows, so it can be rerun without repeating the experiments.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")   # draw to files only, no window
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
SPARK_ALGORITHMS = ("spark_freqItems", "spark_cms_rerank")   # drawn dashed in the plots
MARKERS = "os^Dvx<>p*"


def load_latest_runs(path):
    """{column: rows of its latest run}; each run starts with a _header line."""
    runs, current = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if "_header" in entry:
            current = []
        elif "_error" in entry:
            continue   # failed runs are logged but not reported
        elif current is not None:
            current.append(entry)
            runs[entry["column"]] = current
    return runs


def format_bytes(n):
    if n is None:
        return "-"
    return f"{n / 1024:,.1f} KiB" if n >= 1024 else f"{n} B"


def format_number(value, digits=3):
    return "-" if value is None else f"{value:.{digits}f}"


# ---------------------------------------------------------------- tables

def full_table(rows):
    """One markdown line per result row (algorithm x budget)."""
    lines = ["| Algorithm | Budget | Params | Precision@k | Recall@k | Rel. count err | "
             "Wall s | Items/s | Model size | tracemalloc peak |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(
            f"| {r['algorithm']} | {format_bytes(r['budget'])} | {r['params']} | "
            f"{format_number(r['precision'])} | {format_number(r['recall'])} | "
            f"{format_number(r['rel_err'])} | {r['wall_s']:.2f} | {r['items_s']:,.0f} | "
            f"{format_bytes(r['model_bytes'])} | {format_bytes(r['tracemalloc'])} |")
    return "\n".join(lines)


def pivot_table(title, rows, algorithms, budgets, key, fmt):
    """Algorithms as rows, budgets as columns, one metric in the cells."""
    lines = [f"### {title}", "",
             "| Algorithm | " + " | ".join(format_bytes(b) for b in budgets) + " |",
             "|---|" + "---|" * len(budgets)]
    for algorithm in algorithms:
        cells = []
        for budget in budgets:
            match = next((r for r in rows
                          if r["algorithm"] == algorithm and r["budget"] == budget), None)
            cells.append(fmt(match[key]) if match and match[key] is not None else "-")
        lines.append(f"| {algorithm} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- plots

def style_of(algorithms):
    """Colour and marker per algorithm, the same in every panel."""
    return {a: {"color": plt.cm.tab10(i % 10), "marker": MARKERS[i % len(MARKERS)],
                "linestyle": "--" if a in SPARK_ALGORITHMS else "-"}
            for i, a in enumerate(algorithms)}


def draw_lines(ax, rows, algorithms, styles, key, transform=lambda v: v):
    for algorithm in algorithms:
        points = sorted((r["budget"], transform(r[key])) for r in rows
                        if r["algorithm"] == algorithm and r[key] is not None)
        if points:
            xs, ys = zip(*points)
            ax.plot(xs, ys, label=algorithm, markersize=4, **styles[algorithm])
    ax.set_xscale("log", base=2)
    ax.grid(alpha=.3)


def exact_row(rows):
    return next((r for r in rows if r["algorithm"] == "exact"), None)


def mark_exact_fits(axes, exact_bytes, speed=None):
    """Vertical dotted line at the budget where the exact counter first fits in memory.

    With a speed, the exact baseline is drawn as a horizontal line only from that
    budget on: below it, exact cannot run within the budget.
    """
    for ax in axes:
        ax.axvline(exact_bytes, color="black", linestyle=":", linewidth=1)
        low, high = ax.get_xlim()
        ax.set_xlim(min(low, exact_bytes / 1.3), max(high, exact_bytes * 1.3))
        if speed is not None:
            ax.hlines(speed, exact_bytes, ax.get_xlim()[1], color="black", linestyle=":",
                      linewidth=1.5, label="exact (when it fits)")


def plot_quality(all_runs, runs, algorithms, styles):
    """Grid: one panel column per stream column; recall on top, count accuracy below."""
    fig, axes = plt.subplots(2, len(runs), figsize=(max(3.6 * len(runs), 8), 6.4),
                             sharex=True, squeeze=False)
    for j, (column, rows) in enumerate(runs.items()):
        top, bottom = axes[0][j], axes[1][j]
        draw_lines(top, rows, algorithms, styles, "recall")
        # Count accuracy = 1 - relative error (floored at 0), so up is better in every panel.
        draw_lines(bottom, rows, algorithms, styles, "rel_err",
                   transform=lambda err: max(0.0, 1.0 - err))
        top.set_ylim(-0.02, 1.02)
        bottom.set_ylim(-0.02, 1.02)
        top.set_title(f"{column} ({rows[0]['distinct']:,} distinct)", fontsize=9)
        bottom.set_xlabel("memory budget (bytes)")
        if j == 0:
            top.set_ylabel("recall@k")
            bottom.set_ylabel("count accuracy of top-k (1 - rel. error)")
        exact = exact_row(all_runs[column])
        if exact:
            mark_exact_fits([top, bottom], exact["model_bytes"])
    handles, labels = axes[0][0].get_legend_handles_labels()
    handles.append(plt.Line2D([], [], color="black", linestyle=":"))
    labels.append("exact fits in memory from here")
    fig.legend(handles, labels, loc="lower center", ncol=min(len(labels), 5), fontsize=7)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(FIGURES / "quality.png", dpi=150)
    plt.close(fig)


def plot_throughput(all_runs, runs, algorithms, styles):
    """Items/second against budget, one panel per column; exact only where it fits."""
    fig, axes = plt.subplots(1, len(runs), figsize=(max(3.6 * len(runs), 8), 4),
                             sharex=True, sharey=True, squeeze=False)
    for ax, (column, rows) in zip(axes[0], runs.items()):
        draw_lines(ax, rows, algorithms, styles, "items_s")
        ax.set_yscale("log")
        ax.set_title(column, fontsize=9)
        ax.set_xlabel("memory budget (bytes)")
        exact = exact_row(all_runs[column])
        if exact:
            mark_exact_fits([ax], exact["model_bytes"], speed=exact["items_s"])
    axes[0][0].set_ylabel("items / second")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=min(len(labels), 5), fontsize=7)
    fig.tight_layout(rect=(0, 0.18, 1, 1))
    fig.savefig(FIGURES / "throughput.png", dpi=150)
    plt.close(fig)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS / "compare.jsonl"
    FIGURES.mkdir(parents=True, exist_ok=True)

    runs = load_latest_runs(path)
    approx_runs = {c: [r for r in rows if r["algorithm"] != "exact"] for c, rows in runs.items()}
    algorithms = list(dict.fromkeys(r["algorithm"] for rows in approx_runs.values()
                                    for r in rows))
    styles = style_of(algorithms)

    # Markdown report: per column a full table, then one pivot per key metric.
    report = ["# Comparison results", "",
              "Quality is measured against the exact top-k. Spark rows are batch jobs that "
              "include reading the parquet file, and `spark_freqItems` returns no counts.", "",
              "![quality](figures/quality.png)", "", "![throughput](figures/throughput.png)", ""]
    for column, rows in runs.items():
        approx = approx_runs[column]
        budgets = sorted({r["budget"] for r in approx})
        algos = list(dict.fromkeys(r["algorithm"] for r in approx))
        report += [f"## Column `{column}` (N = {rows[0]['n']:,}, "
                   f"distinct = {rows[0]['distinct']:,})", "",
                   full_table(rows), "",
                   pivot_table("Recall@k by budget", approx, algos, budgets,
                               "recall", format_number),
                   pivot_table("Relative count error by budget", approx, algos, budgets,
                               "rel_err", format_number),
                   pivot_table("Throughput (items/s) by budget", approx, algos, budgets,
                               "items_s", lambda v: f"{v:,.0f}")]
    (RESULTS / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")

    plot_quality(runs, approx_runs, algorithms, styles)
    plot_throughput(runs, approx_runs, algorithms, styles)
    print("wrote results/report.md, figures/quality.png, figures/throughput.png")


if __name__ == "__main__":
    main()
