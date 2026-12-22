"""Plot how quality, speed and memory change with stream length N.

    python scripts/scalability_report.py

Input: results/scalability.jsonl (written by `compare_algorithms.py --max-rows ...`),
plus the full-stream run in results/compare.jsonl as the largest N. Only the budgets
used in the scalability runs are drawn.

Writes results/figures/scalability_<column>.png, one per column. One panel column per
budget; rows: recall@k, throughput, and modeled memory. In the memory row the dashed
line is the budget, and the exact counter's growing size is drawn against it.
Reads only the saved rows, so it can be rerun without repeating the experiments.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
MARKERS = "os^Dvx<>p*"


def load_runs(path, runs):
    """Add the latest rows of every (column, N) found in `path` to `runs`."""
    current = None
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if "_header" in entry:
            current = []
        elif "_error" in entry or current is None:
            continue
        else:
            current.append(entry)
            runs[(entry["column"], entry["n"])] = current   # later runs replace earlier


def format_count(n):
    return f"{n / 1e6:.2g}M" if n >= 1_000_000 else f"{n / 1e3:.0f}k"


def format_bytes(n):
    return f"{n / 1024:,.0f} KiB" if n >= 1024 else f"{n} B"


def plot_column(column, by_n, budgets, names):
    sizes = sorted(by_n)
    exact = {n: next(r for r in by_n[n] if r["algorithm"] == "exact") for n in sizes}
    colors = {name: f"C{i}" for i, name in enumerate(names)}

    fig, axes = plt.subplots(3, len(budgets), figsize=(3.4 * len(budgets), 8.5),
                             sharex=True, squeeze=False)
    for col, budget in enumerate(budgets):
        for i, name in enumerate(names):
            points = [(n, r) for n in sizes for r in by_n[n]
                      if r["algorithm"] == name and r["budget"] == budget]
            if not points:
                continue
            style = dict(color=colors[name], marker=MARKERS[i % len(MARKERS)],
                         label=name, markersize=5)
            axes[0][col].plot([n for n, _ in points], [r["recall"] for _, r in points], **style)
            axes[1][col].plot([n for n, _ in points], [r["items_s"] for _, r in points], **style)

        axes[1][col].plot(sizes, [exact[n]["items_s"] for n in sizes], "k:", label="exact")
        axes[2][col].plot(sizes, [exact[n]["model_bytes"] / budget for n in sizes], "k:",
                          marker="o", label="exact counter size")
        axes[2][col].axhline(1, color="tab:red", linestyle="--", label="budget")

        axes[0][col].set_title(format_bytes(budget), fontsize=10)
        axes[0][col].set_ylim(-0.02, 1.02)
        axes[1][col].set_yscale("log")
        axes[2][col].set_yscale("log")
        axes[2][col].set_xlabel("stream length N")
        for row in range(3):
            axes[row][col].set_xscale("log")
            axes[row][col].grid(alpha=0.3)
        # Label the ticks with the sizes that were actually run (log-scale default labels overlap).
        axes[2][col].set_xticks(sizes)
        axes[2][col].set_xticklabels([format_count(n) for n in sizes], fontsize=8)
        axes[2][col].minorticks_off()

    axes[0][0].set_ylabel("recall@k")
    axes[1][0].set_ylabel("items / second")
    axes[2][0].set_ylabel("exact size / budget\n(below 1x: exact fits)")
    low = min(exact[n]["model_bytes"] for n in sizes) / max(budgets)
    high = max(exact[n]["model_bytes"] for n in sizes) / min(budgets)
    for ax in axes[2]:
        ax.set_ylim(min(low, 1) / 1.5, max(high, 1) * 1.5)   # one shared range, 1x always visible
        ax.set_yticks([t for t in (0.1, 0.3, 1, 3, 10, 30, 100, 300) if ax.get_ylim()[0] <= t <= ax.get_ylim()[1]])
        ax.set_yticklabels([f"{t:g}x" for t in ax.get_yticks()], fontsize=8)
        ax.minorticks_off()
    handles, labels = {}, {}
    for ax in axes.ravel():
        for h, label in zip(*ax.get_legend_handles_labels()):
            handles.setdefault(label, h)
    fig.legend(handles.values(), handles.keys(), loc="lower center",
               ncol=min(len(handles), 5), fontsize=8)
    fig.suptitle(f"{column}: scaling with stream length "
                 f"(distinct at largest N: {exact[sizes[-1]]['distinct']:,})")
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / f"scalability_{column}.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main():
    full, prefix = {}, {}
    if (RESULTS / "compare.jsonl").exists():
        load_runs(RESULTS / "compare.jsonl", full)
    if (RESULTS / "scalability.jsonl").exists():
        load_runs(RESULTS / "scalability.jsonl", prefix)

    for column in sorted({c for c, _ in prefix}):
        by_n = {n: rows for (c, n), rows in full.items() if c == column}   # largest N
        by_n.update({n: rows for (c, n), rows in prefix.items() if c == column})
        budgets = sorted({r["budget"] for (c, _), rows in prefix.items() if c == column
                          for r in rows if r["budget"]})
        names = sorted({r["algorithm"] for (c, _), rows in prefix.items() if c == column
                        for r in rows if r["budget"]})
        if len(by_n) < 2:
            print(f"{column}: need at least two stream lengths, found {len(by_n)}")
            continue
        print(f"wrote {plot_column(column, by_n, budgets, names)}")


if __name__ == "__main__":
    main()
