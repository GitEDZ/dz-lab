"""Customer machine learning, done the careful way.

Part A  Who will order in the next 30 days? Snapshot features, a time-based split,
        discrimination (AUC), calibration, and lift against a simple recency rule.
Part B  Why do Plus members cancel? Recover the planted driver, show the best score any
        model could reach on this data, and show a leaky feature producing a fake great score.
Part C  Segments: k-means on recency, frequency and spend, checked against future behaviour.

    uv run python projects/07-customer-ml/customer_ml.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
REPO_ROOT = Path(os.environ.get("DZ_LAB_ROOT", HERE.parents[1]))
TRAIN_END, TEST_START = "2025-06-01", "2025-08-01"  # the gap keeps label windows apart
ORDER_FEATURES = [
    "orders_30",
    "orders_90",
    "orders_365",
    "days_since_last_order",
    "revenue_365",
    "tenure_days",
    "is_plus",
    "tickets_90",
    "snap_month",
]


def connect() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(REPO_ROOT / "data" / "warehouse.duckdb"), read_only=True)


# ---- Part A: will the customer order in the next 30 days? ----------------------------


def order_snapshots(con) -> pd.DataFrame:
    """One row per customer per month-start. Features look back, the label looks forward."""
    return con.execute("""
        with snaps as (
            select cast(unnest(generate_series(date '2024-07-01', date '2025-11-01',
                                               interval 1 month)) as date) as snap
        ),
        base as (
            select c.customer_id, s.snap, c.signup_date
            from marts.dim_customers c join snaps s on c.signup_date <= s.snap - 60
        ),
        past as (
            select b.customer_id, b.snap,
                count(o.order_id) filter (where o.order_date >= b.snap - 30)  as orders_30,
                count(o.order_id) filter (where o.order_date >= b.snap - 90)  as orders_90,
                count(o.order_id)                                             as orders_365,
                coalesce(sum(o.net_revenue), 0)                               as revenue_365,
                max(o.order_date)                                             as last_order
            from base b left join marts.fct_orders o
              on o.customer_id = b.customer_id
             and o.order_date < b.snap and o.order_date >= b.snap - 365
            group by 1, 2
        ),
        future as (
            select b.customer_id, b.snap, count(o.order_id) > 0 as ordered_next_30
            from base b left join marts.fct_orders o
              on o.customer_id = b.customer_id
             and o.order_date >= b.snap and o.order_date < b.snap + 30
            group by 1, 2
        ),
        tickets as (
            select b.customer_id, b.snap, count(t.ticket_id) as tickets_90
            from base b left join marts.fct_support_tickets t
              on t.customer_id = b.customer_id
             and t.opened_date < b.snap and t.opened_date >= b.snap - 90
            group by 1, 2
        )
        select b.customer_id, b.snap,
            p.orders_30, p.orders_90, p.orders_365, p.revenue_365,
            coalesce(b.snap - p.last_order, 400) as days_since_last_order,
            b.snap - b.signup_date as tenure_days,
            exists (select 1 from marts.fct_subscriptions s
                    where s.customer_id = b.customer_id and s.started_on < b.snap
                      and (s.ended_on is null or s.ended_on >= b.snap)) as is_plus,
            k.tickets_90, month(b.snap) as snap_month,
            f.ordered_next_30
        from base b
        join past p using (customer_id, snap)
        join future f using (customer_id, snap)
        join tickets k using (customer_id, snap)
        order by b.customer_id, b.snap   -- fixed row order keeps every run identical
    """).df()


def calibration_table(y: np.ndarray, p: np.ndarray, bins: int = 10) -> list[dict]:
    """Group customers by predicted probability; compare the prediction with what happened."""
    order = np.argsort(p)
    return [
        {"predicted": float(p[idx].mean()), "actual": float(y[idx].mean()), "n": len(idx)}
        for idx in np.array_split(order, bins)
    ]


def score(y: np.ndarray, p: np.ndarray) -> dict:
    top = np.argsort(-p)[: len(p) // 10]
    return {
        "auc": float(roc_auc_score(y, p)),
        "average_precision": float(average_precision_score(y, p)),
        "top_decile_rate": float(y[top].mean()),
        "top_decile_lift": float(y[top].mean() / y.mean()),
    }


def part_a(con) -> dict:
    df = order_snapshots(con)
    df["snap"] = pd.to_datetime(df["snap"])
    train, test = df[df.snap <= TRAIN_END], df[df.snap >= TEST_START]
    Xtr, ytr = train[ORDER_FEATURES].astype(float), train["ordered_next_30"].to_numpy()
    Xte, yte = test[ORDER_FEATURES].astype(float), test["ordered_next_30"].to_numpy()
    out = {
        "train_rows": len(train),
        "test_rows": len(test),
        "base_rate": float(yte.mean()),
        "models": {},
    }

    out["models"]["recency rule"] = score(yte, -Xte["days_since_last_order"].to_numpy())
    logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
    logit.fit(Xtr, ytr)
    p_logit = logit.predict_proba(Xte)[:, 1]
    out["models"]["logistic regression"] = score(yte, p_logit) | {
        "brier": float(brier_score_loss(yte, p_logit))
    }
    gbm = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0)
    gbm.fit(Xtr, ytr)
    p_gbm = gbm.predict_proba(Xte)[:, 1]
    out["models"]["gradient boosting"] = score(yte, p_gbm) | {
        "brier": float(brier_score_loss(yte, p_gbm))
    }
    out["brier_of_always_guessing_base_rate"] = float(
        brier_score_loss(yte, np.full(len(yte), ytr.mean()))
    )
    out["calibration_gradient_boosting"] = calibration_table(yte, p_gbm)

    # Which inputs matter: shuffle one column at a time and see how much AUC falls.
    rng, base_auc, importance = np.random.default_rng(0), roc_auc_score(yte, p_gbm), {}
    for col in ORDER_FEATURES:
        shuffled = Xte.copy()
        shuffled[col] = rng.permutation(shuffled[col].to_numpy())
        importance[col] = float(base_auc - roc_auc_score(yte, gbm.predict_proba(shuffled)[:, 1]))
    out["auc_drop_when_shuffled"] = dict(sorted(importance.items(), key=lambda kv: -kv[1]))
    return out


# ---- Part B: why do Plus members cancel? ---------------------------------------------


def churn_snapshots(con) -> pd.DataFrame:
    """One row per subscription per renewal: the day before each 30-day anniversary."""
    return con.execute("""
        with renewals as (
            select s.subscription_id, s.customer_id, s.started_on, s.ended_on, s.tenure_days,
                   k as renewal_number, s.started_on + 30 * k - 1 as snap
            from marts.fct_subscriptions s,
                 (select cast(unnest(generate_series(1, 24)) as integer) as k) g
            where s.started_on + 30 * k - 1 + 30 <= date '2025-12-31'
              and (s.ended_on is null or s.ended_on > s.started_on + 30 * k - 1)
        )
        select r.subscription_id, r.snap, r.renewal_number,
            (select count(*) from marts.fct_support_tickets t
              where t.customer_id = r.customer_id
                and t.opened_date <= r.snap and t.opened_date > r.snap - 30) > 0
                as ticket_last_30,
            (select count(*) from marts.fct_orders o
              where o.customer_id = r.customer_id
                and o.order_date <= r.snap and o.order_date > r.snap - 30) as orders_30,
            (select count(*) from marts.fct_orders o
              where o.customer_id = r.customer_id
                and o.order_date <= r.snap and o.order_date > r.snap - 90) as orders_90,
            r.tenure_days as total_tenure_days,   -- LEAK: computed from the end date
            r.ended_on is not null and r.ended_on <= r.snap + 30 as churned_next_30
        from renewals r
        order by r.subscription_id, r.snap
    """).df()


def part_b(con) -> dict:
    df = churn_snapshots(con)
    df["snap"] = pd.to_datetime(df["snap"])
    y = df["churned_next_30"].to_numpy()
    ticket = df["ticket_last_30"].to_numpy()
    r1, r0, n1, n0 = y[ticket].mean(), y[~ticket].mean(), ticket.sum(), (~ticket).sum()
    se = np.sqrt(r1 * (1 - r1) / n1 + r0 * (1 - r0) / n0)
    truths = json.loads((REPO_ROOT / "data" / "raw" / "truths.json").read_text())

    train, test = df[df.snap <= TRAIN_END], df[df.snap >= TEST_START]
    honest = ["ticket_last_30", "orders_30", "orders_90", "renewal_number"]
    leaky = honest + ["total_tenure_days"]

    def fit_auc(cols: list[str]) -> float:
        m = HistGradientBoostingClassifier(max_iter=100, random_state=0)
        m.fit(train[cols].astype(float), train["churned_next_30"])
        return float(
            roc_auc_score(test["churned_next_30"], m.predict_proba(test[cols].astype(float))[:, 1])
        )

    return {
        "rows": len(df),
        "churn_rate": float(y.mean()),
        "churn_rate_with_recent_ticket": float(r1),
        "churn_rate_without": float(r0),
        "ticket_effect_points": float(r1 - r0),
        "ticket_effect_ci": [float(r1 - r0 - 1.96 * se), float(r1 - r0 + 1.96 * se)],
        "planted_ticket_effect_points": truths["plus_monthly_churn_per_recent_ticket"],
        "auc_planted_driver_only": float(
            roc_auc_score(test["churned_next_30"], test["ticket_last_30"].astype(float))
        ),
        "auc_honest_model": fit_auc(honest),
        "auc_leaky_model": fit_auc(leaky),
    }


# ---- Part C: segments ----------------------------------------------------------------


def part_c(con) -> dict:
    df = order_snapshots(con)
    df = df[pd.to_datetime(df.snap) == "2025-09-01"]
    df = df[df.orders_365 > 0].copy()
    X = np.column_stack(
        [np.log1p(df.days_since_last_order), np.log1p(df.orders_365), np.log1p(df.revenue_365)]
    )
    X = (X - X.mean(axis=0)) / X.std(axis=0)
    df["segment"] = KMeans(n_clusters=4, n_init=10, random_state=0).fit_predict(X)
    g = (
        df.groupby("segment")
        .agg(
            customers=("customer_id", "size"),
            days_since_last_order=("days_since_last_order", "median"),
            orders_last_year=("orders_365", "mean"),
            revenue_last_year=("revenue_365", "mean"),
            ordered_next_30=("ordered_next_30", "mean"),
        )
        .sort_values("ordered_next_30", ascending=False)
    )
    return {"snapshot": "2025-09-01", "segments": g.round(3).to_dict(orient="records")}


def main() -> None:
    con = connect()
    res = {
        "part_a_next_order": part_a(con),
        "part_b_churn": part_b(con),
        "part_c_segments": part_c(con),
    }
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "results.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
