"""The statistics are checked two ways: against textbook values and against simulation."""

from __future__ import annotations

import numpy as np
import pytest
from experiment_kit import (
    compare_means,
    cuped_adjust,
    minimum_detectable_lift,
    obf_boundaries,
    sample_size_per_arm,
    srm_pvalue,
)
from simulate import REPO_ROOT, fernwood, fixed_horizon, peeking


def test_sample_size_matches_textbook_formula():
    # 2 * (1.960 + 0.842)^2 * sd^2 / delta^2 with sd=1, delta=0.1
    assert sample_size_per_arm(mean=1.0, sd=1.0, rel_lift=0.10) == 1570


def test_mde_is_the_inverse_of_sample_size():
    n = sample_size_per_arm(mean=2.0, sd=3.0, rel_lift=0.05)
    assert minimum_detectable_lift(2.0, 3.0, n) == pytest.approx(0.05, rel=0.01)


def test_srm_flags_a_broken_split_and_passes_a_fair_one():
    assert srm_pvalue(5000, 5000) == pytest.approx(1.0)
    assert srm_pvalue(5000, 5400) < 0.001


def test_cuped_cuts_variance_by_one_minus_r_squared():
    rng = np.random.default_rng(0)
    x = rng.normal(size=50_000)
    y = 0.6 * x + rng.normal(scale=0.8, size=50_000)  # correlation 0.6
    y_adj, _ = cuped_adjust(y, x)
    assert y_adj.var() / y.var() == pytest.approx(1 - 0.6**2, abs=0.02)
    assert y_adj.mean() == pytest.approx(y.mean())


def test_obf_boundaries_match_published_values():
    b = obf_boundaries(5)
    assert b[-1] == pytest.approx(2.040, abs=0.03)  # published O'Brien-Fleming, 5 looks
    assert b[0] == pytest.approx(4.562, abs=0.07)


def test_no_effect_is_called_significant_about_5_percent_of_the_time():
    r = fixed_horizon(sims=400, n=1500, lift=0.0, seed=11)
    assert 0.02 <= r["sig"] <= 0.085 and 0.02 <= r["sig_cuped"] <= 0.085


def test_cuped_gives_tighter_intervals_and_more_power():
    r = fixed_horizon(sims=300, n=1500, lift=0.08, seed=12)
    assert r["width_cuped"] < r["width"] * 0.95
    assert r["sig_cuped"] >= r["sig"]


def test_peeking_inflates_false_positives_and_obf_fixes_it():
    r = peeking(sims=400, n=1500, looks=5, seed=13)
    assert r["naive_false_positive"] > 0.09
    assert r["obf_false_positive"] < 0.085


def test_compare_means_ci_is_symmetric_around_the_estimate():
    rng = np.random.default_rng(1)
    c = compare_means(rng.normal(10, 2, 4000), rng.normal(10.5, 2, 4000))
    assert (c.rel_ci[0] + c.rel_ci[1]) / 2 == pytest.approx(c.rel_lift)


def test_fernwood_cuped_interval_covers_the_planted_lift():
    if not (REPO_ROOT / "data" / "warehouse.duckdb").exists():
        pytest.skip("warehouse not built")
    f = fernwood()
    assert f["cuped_ci"][0] <= f["planted_lift"] <= f["cuped_ci"][1]
    assert f["cuped_ci"][1] - f["cuped_ci"][0] < f["plain_ci"][1] - f["plain_ci"][0]
    assert f["srm_p"] > 0.01
