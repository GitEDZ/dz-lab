"""A forecast is trusted only as far as its backtest. These tests pin the backtest down."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from forecasting import (
    HORIZON,
    MODELS,
    REPO_ROOT,
    backtest,
    load_daily,
    planted_effects,
    seasonal_naive,
)


@pytest.fixture(scope="module")
def daily():
    if not (REPO_ROOT / "data" / "warehouse.duckdb").exists():
        pytest.skip("warehouse not built")
    return load_daily()


@pytest.fixture(scope="module")
def result(daily):
    return backtest(daily["revenue"])


def test_every_model_returns_one_value_per_horizon_day(daily):
    history = daily["revenue"].loc[:"2025-06-30"]
    for name, fn in MODELS.items():
        assert len(fn(history)) == HORIZON, name


def test_seasonal_naive_repeats_last_week():
    days = pd.date_range("2025-01-01", periods=21)
    history = pd.Series(np.arange(21.0), index=days)
    assert list(seasonal_naive(history)[:8]) == [14, 15, 16, 17, 18, 19, 20, 14]


def test_models_cannot_see_the_future(daily):
    """Changing every value after the cutoff must not change the forecast."""
    cutoff = "2025-06-30"
    tampered = daily["revenue"].copy()
    tampered.loc["2025-07-01":] *= 100
    for name, fn in MODELS.items():
        a, b = fn(daily["revenue"].loc[:cutoff]), fn(tampered.loc[:cutoff])
        assert np.allclose(a, b), name


def test_regression_beats_both_baselines_and_the_tree_model(result):
    s = result["summary"]
    best_other = min(v["wape"] for k, v in s.items() if k != "calendar regression")
    assert s["calendar regression"]["wape"] < best_other
    assert abs(s["calendar regression"]["bias"]) < 0.05


def test_interval_coverage_is_close_to_80_percent(result):
    assert 0.70 <= result["interval_80_coverage"] <= 0.90


def test_planted_seasonality_is_recovered(daily):
    got = planted_effects(daily["orders"])
    assert got["weekend_vs_weekday"] == pytest.approx(1.20, rel=0.03)
    assert got["november_vs_base"] == pytest.approx(1.15, rel=0.05)
    assert got["december_vs_base"] == pytest.approx(1.40, rel=0.05)
