"""One-off data preparation: sort the games by timestamp and keep only needed columns.

    python scripts/prepare_stream.py

The raw CSV is not perfectly ordered by time, so the stream order is made
explicit here: stable sort by (UTCDate, UTCTime). Experiments then read the
resulting parquet file sequentially from start to finish.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from configs.experiment import CONFIG  # noqa: E402


def main():
    columns = ["UTCDate", "UTCTime"] + CONFIG["prepare_columns"]
    csv_path = ROOT / CONFIG["csv_path"]
    print(f"Reading {csv_path} columns {columns}")

    # Step 1: read only the needed columns, as strings (no type guessing, no NaN conversion).
    df = pd.read_csv(csv_path, usecols=columns, dtype=str, keep_default_na=False)

    # Step 2: count how often a game is earlier than the one before it in the raw file.
    # "YYYY.MM.DD HH:MM:SS" strings compare correctly in text order.
    timestamps = (df["UTCDate"] + " " + df["UTCTime"]).values
    out_of_order = int((timestamps[1:] < timestamps[:-1]).sum())

    # Step 3: a stable sort keeps the original order of games with identical timestamps.
    df = df.sort_values(["UTCDate", "UTCTime"], kind="stable").reset_index(drop=True)

    # Step 4: write the stream file that all experiments read.
    out = ROOT / CONFIG["stream_path"]
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    print(f"{len(df):,} rows written to {out} ({out_of_order:,} out-of-order steps fixed)")
    print(f"time range: {df['UTCDate'].iloc[0]} {df['UTCTime'].iloc[0]} -> "
          f"{df['UTCDate'].iloc[-1]} {df['UTCTime'].iloc[-1]}")


if __name__ == "__main__":
    main()
