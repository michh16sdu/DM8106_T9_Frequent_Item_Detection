import pytest

from t9.budget import (BudgetError, check_budget, model_size_bytes,
                       params_for_budget)


@pytest.mark.parametrize("method", ["misra_gries", "space_saving", "count_min",
                                    "count_sketch", "reservoir"])
@pytest.mark.parametrize("budget", [4_096, 100_000, 10_000_000])
def test_params_never_exceed_budget(method, budget):
    p = params_for_budget(method, budget, depth=4, candidates=50)
    assert model_size_bytes(method, **p.values) <= budget


def test_budget_is_used_efficiently():
    p = params_for_budget("misra_gries", 1600)
    assert p["k"] == 100


def test_too_small_budget_raises():
    with pytest.raises(BudgetError):
        params_for_budget("count_min", 500, candidates=100)


def test_unknown_method_and_check_budget():
    with pytest.raises(BudgetError):
        params_for_budget("nope", 1000)
    with pytest.raises(BudgetError):
        check_budget(11, 10)
