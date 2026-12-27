"""Download the Lichess games from Hugging Face to data/chess_games.csv (about 7 GB)."""
from pathlib import Path

from datasets import load_dataset

ds = load_dataset("RobertZ2011/standard-chess-games-high-elo")
ds["train"].to_csv(Path(__file__).resolve().parent / "chess_games.csv", index=False)
