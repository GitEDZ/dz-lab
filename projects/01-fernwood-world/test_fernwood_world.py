"""Tests prove the planted truths can be recovered from the generated data.

If a test here fails, every later project's grading is suspect, so these run
first in CI.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest
from fernwood_world import DEFAULT_OUT, Truths, simulate, write


@pytest.fixture(scope="module")
def raw() -> dict[str, pd.DataFrame]:
    if not (DEFAULT_OUT / "truths.json").exists():
        write(simulate(Truths()), Truths(), DEFAULT_OUT)
    names = [
        "customers",
        "orders",
        "subscriptions",
        "support_tickets",
        "marketing_spend",
        "experiment_assignments",
    ]
    return {n: pd.read_parquet(DEFAULT_OUT / f"{n}.parquet") for n in names}


@pytest.fixture(scope="module")
def truths() -> dict:
    return json.loads((DEFAULT_OUT / "truths.json").read_text())


def clean_orders(raw):
    o = raw["orders"].drop_duplicates(subset="order_id").copy()
    o["d"] = o["ordered_at"].dt.normalize()
    return o


def test_deterministic_for_same_seed():
    short = Truths(end="2024-02-15")
    a, b = simulate(short), simulate(short)
    pd.testing.assert_frame_equal(a["orders"], b["orders"])


def test_raw_orders_contain_planted_duplicates(raw, truths):
    o = raw["orders"]
    dup_rate = 1 - o["order_id"].nunique() / len(o)
    assert dup_rate == pytest.approx(truths["duplicate_order_row_rate"], abs=0.001)


def test_order_total_identity(raw):
    o = raw["orders"]
    calc = (o["subtotal"] - o["discount_amount"] + o["shipping_fee"]).round(2)
    assert np.allclose(calc, o["order_total"], atol=0.011)


def test_weekend_multiplier_recovered(raw, truths):
    daily = clean_orders(raw).groupby("d").size()
    wk = daily.index.day_of_week >= 5
    assert daily[wk].mean() / daily[~wk].mean() == pytest.approx(
        truths["weekend_multiplier"], rel=0.03
    )


def test_cac_recovered_per_paid_channel(raw, truths):
    spend = raw["marketing_spend"].groupby("channel")["spend"].sum()
    signups = raw["customers"]["acquisition_channel"].value_counts()
    for ch, cac in truths["cac"].items():
        assert spend[ch] / signups[ch] == pytest.approx(cac, rel=0.05)


def test_experiment_ci_covers_planted_lift(raw, truths):
    o = clean_orders(raw)
    a = raw["experiment_assignments"].set_index("customer_id")
    start = pd.Timestamp(truths["experiment_start"])
    pre = o[(o.d >= start - pd.Timedelta(days=61)) & (o.d < start)]
    post = o[(o.d >= start) & (o.d <= pd.Timestamp(truths["experiment_end"]))]
    a["pre"] = pre.groupby("customer_id").size().reindex(a.index, fill_value=0)
    a["post"] = post.groupby("customer_id").size().reindex(a.index, fill_value=0)
    theta = np.cov(a.pre, a.post)[0, 1] / a.pre.var()
    a["y"] = a.post - theta * (a.pre - a.pre.mean())
    g = a.groupby("variant")["y"]
    m, se = g.mean(), np.sqrt((g.var() / g.count()).sum())
    diff = m["treatment"] - m["control"]
    lo, hi = (diff - 1.96 * se) / m["control"], (diff + 1.96 * se) / m["control"]
    assert lo <= truths["experiment_lift"] <= hi


def _share_with_ticket_in_prior_30d(subs: pd.DataFrame, tickets: pd.DataFrame) -> float:
    t = tickets.assign(day=tickets["opened_at"].dt.normalize())
    m = subs.merge(t[["customer_id", "day"]], on="customer_id", how="left")
    m["recent"] = (m["asof"] - m["day"]).dt.days.between(0, 30)
    return m.groupby("subscription_id")["recent"].any().mean()


def test_recent_ticket_raises_plus_churn(raw):
    s = raw["subscriptions"]
    ended = s.dropna(subset=["ended_on"]).assign(asof=lambda x: pd.to_datetime(x["ended_on"]))
    placebo = s.assign(asof=pd.to_datetime(s["started_on"]) + pd.Timedelta(days=45))
    churned = _share_with_ticket_in_prior_30d(ended, raw["support_tickets"])
    baseline = _share_with_ticket_in_prior_30d(placebo, raw["support_tickets"])
    assert churned > 1.4 * baseline
