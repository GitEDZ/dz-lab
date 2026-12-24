"""Guard rails for the modelling: no peeking at the future, and honest scores."""

from __future__ import annotations

import pandas as pd
import pytest
from customer_ml import REPO_ROOT, TEST_START, TRAIN_END, connect, order_snapshots, part_a, part_b


@pytest.fixture(scope="module")
def con():
    if not (REPO_ROOT / "data" / "warehouse.duckdb").exists():
        pytest.skip("warehouse not built")
    return connect()


@pytest.fixture(scope="module")
def a(con):
    return part_a(con)


@pytest.fixture(scope="module")
def b(con):
    return part_b(con)


def test_features_only_look_backwards(con):
    df = order_snapshots(con)
    assert df["days_since_last_order"].min() >= 1  # an order on the snapshot day is the future
    assert (df["orders_30"] <= df["orders_90"]).all()
    assert (df["orders_90"] <= df["orders_365"]).all()


def test_train_label_window_ends_before_test_starts():
    assert pd.Timestamp(TRAIN_END) + pd.Timedelta(days=30) <= pd.Timestamp(TEST_START)


def test_models_beat_the_recency_rule(a):
    m = a["models"]
    assert m["gradient boosting"]["auc"] > m["recency rule"]["auc"] > 0.75
    assert m["logistic regression"]["auc"] > m["recency rule"]["auc"]


def test_predicted_probabilities_match_what_happened(a):
    worst = max(abs(row["predicted"] - row["actual"]) for row in a["calibration_gradient_boosting"])
    assert worst < 0.05
    assert a["models"]["gradient boosting"]["brier"] < a["brier_of_always_guessing_base_rate"]


def test_planted_churn_driver_is_recovered(b):
    lo, hi = b["ticket_effect_ci"]
    assert lo <= b["planted_ticket_effect_points"] <= hi


def test_honest_churn_model_is_near_the_ceiling_and_the_leaky_one_is_caught(b):
    assert b["auc_honest_model"] < 0.60  # churn here is mostly chance; a high score is a red flag
    assert b["auc_leaky_model"] > 0.90  # the leak "works", which is exactly the problem
