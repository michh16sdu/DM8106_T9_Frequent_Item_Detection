import random

import pytest

from t9.algorithms import CLASSES, make_factory
from t9.algorithms.candidates import CandidateSet
from t9.algorithms.exact import ExactCounter
from t9.algorithms.misra_gries import MisraGries
from t9.algorithms.space_saving import SpaceSaving
from t9.budget import model_size_bytes, params_for_budget
from t9.metrics import recall_at_k


def zipf_stream(n=30_000, distinct=500, s=1.2, seed=1):
    rng = random.Random(seed)
    weights = [1 / (i + 1) ** s for i in range(distinct)]
    return [f"item{i}" for i in rng.choices(range(distinct), weights, k=n)]


STREAM = zipf_stream()
TRUTH = ExactCounter()
for x in STREAM:
    TRUTH.update(x)
TRUTH_LIST = TRUTH.topk(len(TRUTH.counts))


def run(algo):
    for x in STREAM:
        algo.update(x)
    return algo


@pytest.mark.parametrize("name", sorted(CLASSES))
def test_finds_most_of_the_top_items_within_budget(name):
    budget = 16_384
    algo = run(make_factory(name, budget, {"depth": 4, "candidates": 50}, seed=3)())
    assert algo.size_bytes() <= budget
    assert recall_at_k(algo.topk(10), TRUTH_LIST, 10) >= 0.8


def test_misra_gries_error_bound():
    k = 50
    mg = run(MisraGries(k))
    for item, true in TRUTH_LIST[:10]:
        est = mg.counters.get(item, 0)
        assert true - len(STREAM) / k <= est <= true


def test_space_saving_never_underestimates_and_tracks_error():
    ss = run(SpaceSaving(50))
    for item, est in ss.counts.items():
        true = TRUTH.counts.get(item, 0)
        assert est >= true
        assert est - ss.errors[item] <= true
    assert sum(ss.counts.values()) == len(STREAM)


def test_candidate_set_keeps_the_largest():
    cs = CandidateSet(3)
    for item, est in [("a", 1), ("b", 5), ("c", 2), ("d", 9), ("a", 7), ("e", 3)]:
        cs.offer(item, est)
    assert dict(cs.top(3)) == {"d": 9, "a": 7, "b": 5}


def test_same_seed_is_reproducible():
    a = run(make_factory("count_sketch", 16_384, seed=5)()).topk(5)
    b = run(make_factory("count_sketch", 16_384, seed=5)()).topk(5)
    assert a == b


def test_measure_gives_each_repeat_its_own_seed():
    from t9.measure import measure
    seeds = []

    def factory(repeat):
        seeds.append(repeat)
        return make_factory("exact")()
    factory.seeded = True
    measure(factory, STREAM, repeats=3, memory=False)
    assert seeds == [0, 1, 2]
    assert make_factory("count_sketch", 16_384).seeded
    assert not getattr(make_factory("exact"), "seeded", False)


def test_ds_budget_matches_model():
    p = params_for_budget("ds_frequent", 5000)
    assert model_size_bytes("ds_frequent", **p.values) <= 5000
    p = params_for_budget("ds_count_min", 20_000, candidates=50)
    assert model_size_bytes("ds_count_min", **p.values) <= 20_000
