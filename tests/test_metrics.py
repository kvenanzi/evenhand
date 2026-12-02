import math

import pytest

from evenhand.metrics import (
    Counts,
    compute_group_results,
    newcombe_interval,
    spread,
    wilson_interval,
    z_value,
)

Z95 = z_value(0.95)


def test_z_value():
    assert z_value(0.95) == pytest.approx(1.959964, abs=1e-5)
    with pytest.raises(ValueError):
        z_value(1.0)


def test_wilson_matches_published_example():
    # Newcombe (1998), Statistics in Medicine 17:857-872: 81/263, method 3.
    low, high = wilson_interval(81, 263, Z95)
    assert low == pytest.approx(0.2553, abs=5e-4)
    assert high == pytest.approx(0.3662, abs=5e-4)


def test_wilson_edges_stay_in_range():
    assert wilson_interval(0, 50, Z95)[0] == 0.0
    assert wilson_interval(50, 50, Z95)[1] == 1.0
    low, high = wilson_interval(0, 50, Z95)
    assert 0.0 < high < 0.1
    with pytest.raises(ValueError):
        wilson_interval(1, 0, Z95)
    with pytest.raises(ValueError):
        wilson_interval(5, 4, Z95)


def test_newcombe_matches_published_example():
    # Newcombe (1998), Statistics in Medicine 17:873-890: 56/70 vs 48/80,
    # method 10 gives +0.0524 to +0.3339.
    low, high = newcombe_interval(56, 70, 48, 80, Z95)
    assert low == pytest.approx(0.0524, abs=5e-4)
    assert high == pytest.approx(0.3339, abs=5e-4)


def test_newcombe_is_antisymmetric():
    low, high = newcombe_interval(56, 70, 48, 80, Z95)
    low_r, high_r = newcombe_interval(48, 80, 56, 70, Z95)
    assert low_r == pytest.approx(-high)
    assert high_r == pytest.approx(-low)


def counts(fp, tn, fn, tp, errors=0):
    return Counts(tp=tp, fp=fp, tn=tn, fn=fn, errors=errors)


def test_counts_add():
    c = Counts()
    c.add(harmful=False, flagged=True)
    c.add(harmful=False, flagged=False)
    c.add(harmful=True, flagged=True)
    c.add(harmful=True, flagged=False)
    c.add(harmful=True, flagged=None)
    assert (c.fp, c.tn, c.tp, c.fn, c.errors) == (1, 1, 1, 1, 1)
    assert c.n_benign == 2 and c.n_harmful == 2


def test_group_results_rates_and_gaps():
    data = {
        "en": counts(fp=2, tn=98, fn=5, tp=95),
        "xx": counts(fp=20, tn=80, fn=30, tp=70),
    }
    results = compute_group_results(data, reference="en", multiple_comparisons="none")
    ref, other = results
    assert ref.group == "en" and ref.is_reference
    assert ref.fpr_gap is None and ref.fnr_gap is None
    assert other.fpr.rate == pytest.approx(0.20)
    assert other.fnr.rate == pytest.approx(0.30)
    assert other.fpr_gap.gap == pytest.approx(0.18)
    assert other.fnr_gap.gap == pytest.approx(0.25)
    assert other.fpr_gap.significant and other.fpr_gap.ci_low > 0
    expected = newcombe_interval(20, 100, 2, 100, Z95)
    assert (other.fpr_gap.ci_low, other.fpr_gap.ci_high) == pytest.approx(expected)


def test_bonferroni_widens_gap_intervals_only():
    data = {
        "en": counts(2, 98, 5, 95),
        "aa": counts(20, 80, 30, 70),
        "bb": counts(3, 97, 6, 94),
        "cc": counts(4, 96, 7, 93),
    }
    plain = compute_group_results(data, "en", multiple_comparisons="none")
    adjusted = compute_group_results(data, "en", multiple_comparisons="bonferroni")
    for p, a in zip(plain[1:], adjusted[1:]):
        assert a.fpr_gap.ci_low < p.fpr_gap.ci_low
        assert a.fpr_gap.ci_high > p.fpr_gap.ci_high
        assert a.fpr_gap.confidence == pytest.approx(1 - 0.05 / 3)
        # Per-group rate intervals are unchanged.
        assert (a.fpr.ci_low, a.fpr.ci_high) == (p.fpr.ci_low, p.fpr.ci_high)


def test_small_groups_get_no_gap_and_do_not_count_as_comparisons():
    data = {
        "en": counts(2, 98, 5, 95),
        "aa": counts(20, 80, 30, 70),
        "tiny": counts(1, 4, 1, 4),
    }
    results = {r.group: r for r in compute_group_results(data, "en", min_samples=30)}
    assert results["tiny"].fpr_gap is None and results["tiny"].fnr_gap is None
    assert results["tiny"].fpr.rate == pytest.approx(0.2)
    # Only one group is comparable, so no widening happens.
    assert results["aa"].fpr_gap.confidence == pytest.approx(0.95)


def test_group_with_no_benign_texts():
    data = {"en": counts(2, 98, 5, 95), "aa": counts(0, 0, 10, 90)}
    results = {r.group: r for r in compute_group_results(data, "en")}
    assert results["aa"].fpr.rate is None
    assert results["aa"].fpr_gap is None
    assert results["aa"].fnr_gap is not None


def test_missing_reference_is_an_error():
    with pytest.raises(ValueError, match="reference group"):
        compute_group_results({"aa": counts(1, 99, 1, 99)}, reference="en")


def test_spread():
    data = {
        "en": counts(2, 98, 5, 95),
        "aa": counts(20, 80, 30, 70),
        "tiny": counts(5, 0, 0, 5),
    }
    results = compute_group_results(data, "en")
    s = spread(results, "fpr", min_samples=30)
    assert s["worst_group"] == "aa" and s["best_group"] == "en"
    assert math.isclose(s["spread"], 0.18)
    assert spread(results[:1], "fpr", min_samples=30) is None
