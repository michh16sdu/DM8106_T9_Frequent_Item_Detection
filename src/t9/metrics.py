"""Top-k quality metrics against an exact ranking."""


def precision_at_k(reported, truth, k):
    """Fraction of the reported items (at most k) that are in the true top-k."""
    true_items = {item for item, _ in truth[:k]}
    rep = [item for item, _ in reported[:k]]
    if not rep:
        return 0.0
    return sum(1 for item in rep if item in true_items) / len(rep)


def recall_at_k(reported, truth, k):
    """Fraction of the true top-k items that were reported."""
    true_items = [item for item, _ in truth[:k]]
    if not true_items:
        return 0.0
    rep = {item for item, _ in reported[:k]}
    return sum(1 for item in true_items if item in rep) / len(true_items)


def relative_count_error(reported, truth, k):
    """Mean |est - true| / true over true top-k items (missing items count as est 0)."""
    est = dict(reported)
    errors = [abs(est.get(item, 0) - c) / c for item, c in truth[:k] if c > 0]
    return sum(errors) / len(errors) if errors else 0.0
