"""Append experiment results (with environment info) to a JSON-lines file."""
import json
import time
from pathlib import Path

from .env_info import env_info


class ResultLog:
    def __init__(self, path, experiment, config=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.header = {"experiment": experiment, "config": config or {},
                       "env": env_info(), "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"_header": self.header}) + "\n")

    def write(self, row):
        """row: dict (e.g. RunResult.to_dict() merged with metrics/params)."""
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str) + "\n")
