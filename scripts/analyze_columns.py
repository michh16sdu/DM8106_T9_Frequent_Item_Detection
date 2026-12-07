"""Which CSV columns have a skewed (Zipf-like) distribution, i.e. a meaningful top-k?

    python scripts/analyze_columns.py

One pass over the CSV (chunked) counts every value per column, cached in
results/column_counts.json. Writes results/column_analysis.md and
results/figures/column_panels.png.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")   # draw to files only, no window
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from configs.experiment import CONFIG  # noqa: E402

CSV = (ROOT / CONFIG["csv_path"]).resolve()
COLUMNS = ["Event", "White", "Black", "Result", "WhiteTitle", "WhiteElo", "BlackElo",
           "WhiteRatingDiff", "UTCDate", "UTCTime", "ECO", "Opening", "Termination",
           "TimeControl"]
PLAYER_COLUMN = "Player (White+Black)"   # extra column: both players of every game
K = CONFIG["top_k"]
CACHE = ROOT / "results" / "column_counts.json"
FIGURE = ROOT / "results" / "figures" / "column_panels.png"
REPORT = ROOT / "results" / "column_analysis.md"
ZIPF_FIT_RANKS = 1000   # the Zipf exponent is fitted on this many top ranks


# ---------------------------------------------------------------- counting

def count_columns():
    """Count every value of every column in one chunked pass over the CSV.

    Returns {column: [count of most frequent value, count of 2nd, ...]} plus the
    row count under "_rows". Only the sorted counts are kept: the value names
    are not needed for a rank-versus-occurrences analysis.
    """
    totals = {column: pd.Series(dtype="int64") for column in COLUMNS}
    players = pd.Series(dtype="int64")
    rows = 0

    for chunk in pd.read_csv(CSV, usecols=COLUMNS, chunksize=500_000, dtype=str,
                             keep_default_na=False):
        rows += len(chunk)
        for column in COLUMNS:
            # Add this chunk's value counts to the running totals.
            totals[column] = totals[column].add(chunk[column].value_counts(), fill_value=0)
        both_players = pd.concat([chunk["White"], chunk["Black"]]).value_counts()
        players = players.add(both_players, fill_value=0)
        print(f"{rows:,} rows", flush=True)

    totals[PLAYER_COLUMN] = players
    counts = {column: sorted(map(int, s.values), reverse=True) for column, s in totals.items()}
    counts["_rows"] = rows
    CACHE.write_text(json.dumps(counts))
    return counts


# ---------------------------------------------------------------- statistics

def zipf_exponent(counts):
    """Fit count ~ rank^(-s) on the top ranks; returns (s, R^2 of the log-log fit).

    A straight line in log-log space means a power law; s near 1 is classic Zipf.
    """
    top = np.array(counts[:ZIPF_FIT_RANKS], dtype=float)
    if len(top) < 5:
        return float("nan"), float("nan")
    log_rank, log_count = np.log(np.arange(1, len(top) + 1)), np.log(top)
    slope, intercept = np.polyfit(log_rank, log_count, 1)
    residual = ((log_count - (slope * log_rank + intercept)) ** 2).sum()
    r_squared = 1 - residual / ((log_count - log_count.mean()) ** 2).sum()
    return -slope, r_squared


def column_statistics(name, counts):
    total = sum(counts)
    distinct = len(counts)
    share = np.array(counts, dtype=float) / total
    entropy = float(-(share * np.log2(share)).sum())
    exponent, r_squared = zipf_exponent(counts)
    return {"name": name, "total": total, "distinct": distinct,
            "top1": counts[0] / total,
            "topk": sum(counts[:K]) / total,   # share of the stream in the k most frequent values
            "zipf_s": exponent, "r2": r_squared,
            # Entropy as a fraction of its maximum: 1.0 = perfectly uniform values.
            "norm_entropy": entropy / math.log2(distinct) if distinct > 1 else 0.0}


# ---------------------------------------------------------------- output

def write_table(stats, rows):
    lines = [f"# Column skew analysis (N = {rows:,} games)", "",
             f"Top-{K} share = fraction of all items that belong to the {K} most frequent "
             f"values. s = fitted Zipf exponent (slope of log-frequency vs log-rank over the "
             f"first {ZIPF_FIT_RANKS} ranks, R² of the fit shown). "
             "Normalised entropy 1.0 means perfectly uniform.", "",
             "| Column | Distinct | Top-1 share | Top-k share | Zipf s | R² | Norm. entropy |",
             "|---|---|---|---|---|---|---|"]
    for s in stats:
        lines.append(f"| {s['name']} | {s['distinct']:,} | {s['top1']:.3f} | {s['topk']:.3f} | "
                     f"{s['zipf_s']:.2f} | {s['r2']:.2f} | {s['norm_entropy']:.2f} |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def plot_panels(stats, data):
    """One panel per column: rank on x, occurrences on y, both linear.

    A good top-k column drops steeply and then has a long tail below the
    dotted line (the level every value would have if they were uniform).
    """
    columns_per_row = 4
    n_rows = math.ceil(len(stats) / columns_per_row)
    fig, axes = plt.subplots(n_rows, columns_per_row,
                             figsize=(4 * columns_per_row, 3.2 * n_rows))

    for ax, s in zip(axes.flat, stats):
        counts = np.array(data[s["name"]], dtype=float)
        ranks = np.arange(1, len(counts) + 1)
        # Draw every one of the top ranks, then thin out the long tail for speed.
        step = max(len(counts) // 3000, 1)
        keep = np.unique(np.concatenate([np.arange(0, min(len(counts), 300)),
                                         np.arange(0, len(counts), step)]))
        ax.fill_between(ranks[keep], counts[keep], color="tab:blue", alpha=.25)
        ax.plot(ranks[keep], counts[keep], color="tab:blue", linewidth=1.8)
        ax.axhline(s["total"] / len(counts), color="gray", linestyle=":", linewidth=1)
        ax.set_xlim(1, len(counts))
        ax.set_ylim(bottom=0)
        ax.set_title(f"{s['name']}: {s['distinct']:,} distinct\ntop-{K} {s['topk']:.1%}",
                     fontsize=8)
        ax.grid(alpha=.3)

    for unused in list(axes.flat)[len(stats):]:
        unused.axis("off")
    fig.supxlabel("rank (linear)")
    fig.supylabel("occurrences (linear; dotted = uniform level)")
    fig.tight_layout()
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE, dpi=130)
    plt.close(fig)


def main():
    data = json.loads(CACHE.read_text()) if CACHE.exists() else count_columns()
    rows = data.pop("_rows")

    stats = [column_statistics(name, counts) for name, counts in data.items()]
    stats.sort(key=lambda s: -s["topk"])

    write_table(stats, rows)
    plot_panels(stats, data)
    print("figure written")


if __name__ == "__main__":
    main()
