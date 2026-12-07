import json
import time

import pytest

from t9.algorithms import ExactCounter, TopKAlgorithm
from t9.budget import BudgetError
from t9.measure import measure, run_memory, run_timed
from t9.metrics import precision_at_k, recall_at_k, relative_count_error
from t9.results import ResultLog


class Sleepy(TopKAlgorithm):
    name = "sleepy"

    def update(self, item):
        time.sleep(0.001)

    def topk(self, k):
        return []

    def size_bytes(self):
        return 10


def test_timed_run_counts_and_times():
    stream = list(range(50))
    algo, res = run_timed(Sleepy, stream)
    assert res.n_items == 50
    assert res.wall_s >= 0.05
    assert res.throughput_items_s == pytest.approx(50 / res.wall_s)


def test_chunked_stream():
    chunks = [[1, 1, 2], [2, 2, 3]]
    algo, res = run_timed(ExactCounter, chunks, chunked=True)
    assert res.n_items == 6
    assert algo.topk(1) == [(2, 3)]


def test_budget_violation_detected():
    with pytest.raises(BudgetError):
        run_timed(Sleepy, [1], budget_bytes=5)


def test_memory_pass_sees_growth():
    stream = list(range(20_000))
    _, small = run_memory(ExactCounter, stream[:100])
    _, big = run_memory(ExactCounter, stream)
    assert big.tracemalloc_peak_bytes > 10 * small.tracemalloc_peak_bytes
    assert big.rss_peak_bytes >= big.rss_baseline_bytes


def test_measure_returns_repeats_and_memory():
    algo, results = measure(ExactCounter, [1, 2, 2, 3] * 100, repeats=3)
    assert len(results) == 3
    assert all(r.wall_s is not None for r in results)
    assert results[-1].tracemalloc_peak_bytes > 0


def test_metrics():
    truth = [("a", 10), ("b", 8), ("c", 5), ("d", 1)]
    reported = [("a", 9), ("c", 5), ("x", 3)]
    assert precision_at_k(reported, truth, 3) == pytest.approx(2 / 3)
    assert recall_at_k(reported, truth, 3) == pytest.approx(2 / 3)
    assert relative_count_error(reported, truth, 3) == pytest.approx(
        (0.1 + 1.0 + 0.0) / 3)


def test_result_log(tmp_path):
    log = ResultLog(tmp_path / "r.jsonl", "test", {"k": 10})
    log.write({"a": 1})
    lines = [json.loads(l) for l in (tmp_path / "r.jsonl").read_text().splitlines()]
    assert lines[0]["_header"]["env"]["python"]
    assert lines[1] == {"a": 1}
