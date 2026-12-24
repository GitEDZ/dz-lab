"""Forecast daily revenue 28 days ahead, and prove the forecast with a backtest.

Three ideas, in order:
  1. Baselines first. A forecast is only good if it beats "same as last week".
  2. Backtest honestly: stand at a past date, forecast using only what was known then,
     compare with what happened. Repeat from many dates.
  3. Prefer the model you can explain. Here a trend-plus-calendar regression beats both
     the baselines and a gradient-boosted tree model, once its trend has the right shape.

    uv run python projects/06-forecasting/forecasting.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

HERE = Path(__file__).resolve().parent
REPO_ROOT = Path(os.environ.get("DZ_LAB_ROOT", HERE.parents[1]))
HORIZON = 28


def load_daily() -> pd.DataFrame:
    """One row per day: net revenue and orders placed, from the tested warehouse."""
    con = duckdb.connect(str(REPO_ROOT / "data" / "warehouse.duckdb"), read_only=True)
    df = con.execute("""
        select order_date as day, sum(net_revenue) as revenue, count(*) as orders
        from marts.fct_orders group by 1 order by 1
    """).df()
    df["day"] = pd.to_datetime(df["day"])
    return df.set_index("day").asfreq("D").fillna(0.0)


# ---- models: each takes history (a Series) and returns HORIZON forecasts ---------------


def naive_last_value(history: pd.Series) -> np.ndarray:
    return np.repeat(history.iloc[-1], HORIZON)


def seasonal_naive(history: pd.Series) -> np.ndarray:
    """Each future weekday repeats the same weekday from the last observed week."""
    return np.tile(history.iloc[-7:].to_numpy(), HORIZON // 7 + 1)[:HORIZON]


def calendar_features(days: pd.DatetimeIndex, origin: pd.Timestamp) -> np.ndarray:
    """Intercept, two trend terms, six weekday flags, November and December flags.

    Trend is log(days since launch) plus a linear term: fast early growth that flattens as
    the customer base matures, with room for steady growth on top.
    """
    t = (days - origin).days.to_numpy().astype(float)
    cols = [np.ones(len(days)), np.log(t + 1), t / 365.0]
    cols += [(days.dayofweek == d).astype(float) for d in range(1, 7)]
    cols += [(days.month == m).astype(float) for m in (11, 12)]
    return np.column_stack(cols)


FEATURE_NAMES = [
    "intercept",
    "log_trend",
    "trend",
    "tue",
    "wed",
    "thu",
    "fri",
    "sat",
    "sun",
    "november",
    "december",
]


def fit_calendar_regression(history: pd.Series) -> tuple[np.ndarray, float, pd.Timestamp]:
    """Least squares on log(value). Coefficients are then percentage effects that multiply."""
    origin = history.index[0]
    X = calendar_features(history.index, origin)
    y = np.log(history.clip(lower=1.0).to_numpy())
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid_sd = float(np.std((y - X @ coef)[-180:]))  # recent days: early ones are noisier
    return coef, resid_sd, origin


def calendar_regression(history: pd.Series, return_interval: bool = False):
    coef, sd, origin = fit_calendar_regression(history)
    future = pd.date_range(history.index[-1] + pd.Timedelta(days=1), periods=HORIZON)
    log_pred = calendar_features(future, origin) @ coef
    if return_interval:  # 80% interval: 1.28 standard deviations either side, in log space
        return np.exp(log_pred), np.exp(log_pred - 1.2816 * sd), np.exp(log_pred + 1.2816 * sd)
    return np.exp(log_pred)


def _tree_rows(series: pd.Series, days: pd.DatetimeIndex) -> np.ndarray:
    """Features known HORIZON days ahead: calendar, plus values from 28 to 55 days earlier."""
    lag = lambda k: series.reindex(days - pd.Timedelta(days=k)).to_numpy()  # noqa: E731
    recent = np.column_stack([lag(k) for k in range(HORIZON, HORIZON + 28)])
    return np.column_stack(
        [
            (days - series.index[0]).days,
            days.dayofweek,
            days.month,
            lag(HORIZON),
            lag(HORIZON + 7),
            np.nanmean(recent, axis=1),
        ]
    )


def gradient_boosting(history: pd.Series) -> np.ndarray:
    train_days = history.index[HORIZON + 28 :]
    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0)
    model.fit(_tree_rows(history, train_days), history.loc[train_days].to_numpy())
    future = pd.date_range(history.index[-1] + pd.Timedelta(days=1), periods=HORIZON)
    return model.predict(_tree_rows(history, future))


MODELS = {
    "naive (last value)": naive_last_value,
    "seasonal naive (last week)": seasonal_naive,
    "gradient boosting": gradient_boosting,
    "calendar regression": calendar_regression,
}


# ---- backtest -----------------------------------------------------------------------


def backtest(series: pd.Series, first_origin: str = "2025-01-01", step_days: int = 28) -> dict:
    """Rolling-origin backtest. At each origin the model sees only days before the origin."""
    folds, origin = [], pd.Timestamp(first_origin)
    while origin + pd.Timedelta(days=HORIZON - 1) <= series.index[-1]:
        history = series.loc[: origin - pd.Timedelta(days=1)]
        actual = series.loc[origin : origin + pd.Timedelta(days=HORIZON - 1)].to_numpy()
        fold = {"origin": origin.date().isoformat(), "actual_total": float(actual.sum())}
        for name, fn in MODELS.items():
            pred = fn(history)
            fold[name] = {
                "abs_err": float(np.abs(pred - actual).sum()),
                "err": float((pred - actual).sum()),
            }
        _, lo, hi = calendar_regression(history, return_interval=True)
        fold["covered"] = int(((actual >= lo) & (actual <= hi)).sum())
        folds.append(fold)
        origin += pd.Timedelta(days=step_days)
    total = sum(f["actual_total"] for f in folds)
    summary = {
        name: {
            "wape": sum(f[name]["abs_err"] for f in folds) / total,
            "bias": sum(f[name]["err"] for f in folds) / total,
        }
        for name in MODELS
    }
    coverage = sum(f["covered"] for f in folds) / (len(folds) * HORIZON)
    return {"folds": folds, "summary": summary, "interval_80_coverage": coverage}


def planted_effects(orders: pd.Series) -> dict:
    """Read the seasonality back out of the fitted coefficients (on order counts)."""
    coef, _, _ = fit_calendar_regression(orders)
    c = dict(zip(FEATURE_NAMES, coef, strict=True))
    weekday = np.mean([0.0, c["tue"], c["wed"], c["thu"], c["fri"]])  # Monday is the baseline
    weekend = np.mean([c["sat"], c["sun"]])
    return {
        "weekend_vs_weekday": float(np.exp(weekend - weekday)),
        "november_vs_base": float(np.exp(c["november"])),
        "december_vs_base": float(np.exp(c["december"])),
    }


def main() -> None:
    daily = load_daily()
    res = backtest(daily["revenue"])
    res["planted_effects_recovered"] = planted_effects(daily["orders"])
    res["planted_truth"] = {
        k: v
        for k, v in json.loads((REPO_ROOT / "data" / "raw" / "truths.json").read_text()).items()
        if "multiplier" in k
    }
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "results.json").write_text(json.dumps(res, indent=2))
    print(f"{len(res['folds'])} forecasts of {HORIZON} days each, 2025\n")
    for name, s in sorted(res["summary"].items(), key=lambda kv: -kv[1]["wape"]):
        print(f"{name:28s} error {s['wape']:6.1%}   bias {s['bias']:+6.1%}")
    print(f"\n80% interval contained the actual value {res['interval_80_coverage']:.0%} of days")
    print("recovered:", {k: round(v, 3) for k, v in res["planted_effects_recovered"].items()})
    print("planted:  ", res["planted_truth"])


if __name__ == "__main__":
    main()
