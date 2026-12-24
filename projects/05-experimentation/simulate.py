"""Prove the tools work by running thousands of fake experiments where the truth is known.

Customers here behave like Fernwood customers: each has a personal buying rate (lognormal),
and order counts before and during the test are Poisson draws from that same rate. That
shared rate is why pre-test orders predict in-test orders, which is what CUPED exploits.

    uv run python projects/05-experimentation/simulate.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import duckdb
import numpy as np
from experiment_kit import (
    compare_means,
    cuped_adjust,
    minimum_detectable_lift,
    obf_boundaries,
    sample_size_per_arm,
    srm_pvalue,
)

HERE = Path(__file__).resolve().parent
REPO_ROOT = Path(os.environ.get("DZ_LAB_ROOT", HERE.parents[1]))
DAYS = 61
BASE_RATE = 1 / 45
SIGMA = 0.6


def draw_customers(rng, n: int, lift: float, looks: int = 1):
    """Return (pre_orders, in_test_orders_by_look) for one arm."""
    rate = BASE_RATE * rng.lognormal(0, SIGMA, n)
    pre = rng.poisson(rate * DAYS)
    post = rng.poisson((rate * (1 + lift) * DAYS / looks)[:, None], (n, looks))
    return pre, post


def fixed_horizon(sims: int, n: int, lift: float, seed: int) -> dict:
    """Run `sims` experiments; report how often we call a winner and how wide the CI is."""
    rng = np.random.default_rng(seed)
    out = {
        k: [] for k in ("sig", "sig_cuped", "cover", "cover_cuped", "width", "width_cuped", "corr")
    }
    for _ in range(sims):
        pre_c, post_c = draw_customers(rng, n, 0.0)
        pre_t, post_t = draw_customers(rng, n, lift)
        yc, yt = post_c[:, 0].astype(float), post_t[:, 0].astype(float)
        plain = compare_means(yc, yt)
        x, y = np.concatenate([pre_c, pre_t]), np.concatenate([yc, yt])
        y_adj, _ = cuped_adjust(y, x)
        adj = compare_means(y_adj[:n], y_adj[n:])
        out["sig"].append(plain.p_value < 0.05)
        out["sig_cuped"].append(adj.p_value < 0.05)
        out["cover"].append(plain.rel_ci[0] <= lift <= plain.rel_ci[1])
        out["cover_cuped"].append(adj.rel_ci[0] <= lift <= adj.rel_ci[1])
        out["width"].append(plain.rel_ci[1] - plain.rel_ci[0])
        out["width_cuped"].append(adj.rel_ci[1] - adj.rel_ci[0])
        out["corr"].append(np.corrcoef(x, y)[0, 1])
    return {k: float(np.mean(v)) for k, v in out.items()}


def peeking(sims: int, n: int, looks: int, seed: int) -> dict:
    """No true effect. How often does each stopping rule declare a winner anyway?"""
    rng = np.random.default_rng(seed)
    bounds = obf_boundaries(looks)
    naive = obf = 0
    for _ in range(sims):
        _, post_c = draw_customers(rng, n, 0.0, looks)
        _, post_t = draw_customers(rng, n, 0.0, looks)
        cum_c, cum_t = np.cumsum(post_c, axis=1), np.cumsum(post_t, axis=1)
        z = np.array(
            [
                abs(compare_means(cum_c[:, k].astype(float), cum_t[:, k].astype(float)).z)
                for k in range(looks)
            ]
        )
        naive += bool((z > 1.96).any())
        obf += bool((z > bounds).any())
    return {
        "naive_false_positive": naive / sims,
        "obf_false_positive": obf / sims,
        "boundaries": [round(float(b), 3) for b in bounds],
    }


def fernwood() -> dict:
    """The real (simulated-company) test from project 01, analysed both ways."""
    truths = json.loads((REPO_ROOT / "data" / "raw" / "truths.json").read_text())
    con = duckdb.connect(str(REPO_ROOT / "data" / "warehouse.duckdb"), read_only=True)
    df = con.execute("""
        select c.free_ship_2025_variant as variant,
               count(o.order_id) filter (where o.order_date >= date '2025-04-01'
                                           and o.order_date <  date '2025-06-01') as pre,
               count(o.order_id) filter (where o.order_date between date '2025-06-01'
                                                                and date '2025-07-31') as post
        from marts.dim_customers c
        left join marts.fct_orders o using (customer_id)
        where c.free_ship_2025_variant is not null
        group by c.customer_id, c.free_ship_2025_variant
    """).df()
    is_t = (df["variant"] == "treatment").to_numpy()
    y, x = df["post"].to_numpy(float), df["pre"].to_numpy(float)
    plain = compare_means(y[~is_t], y[is_t])
    y_adj, _ = cuped_adjust(y, x)
    adj = compare_means(y_adj[~is_t], y_adj[is_t])
    n = int(min(is_t.sum(), (~is_t).sum()))
    sd, mean = float(y[~is_t].std(ddof=1)), float(y[~is_t].mean())
    rho = float(np.corrcoef(x, y)[0, 1])
    return {
        "planted_lift": truths["experiment_lift"],
        "n_control": int((~is_t).sum()),
        "n_treatment": int(is_t.sum()),
        "srm_p": srm_pvalue(int((~is_t).sum()), int(is_t.sum())),
        "plain_lift": plain.rel_lift,
        "plain_ci": plain.rel_ci,
        "plain_p": plain.p_value,
        "cuped_lift": adj.rel_lift,
        "cuped_ci": adj.rel_ci,
        "cuped_p": adj.p_value,
        "pre_post_correlation": rho,
        "mde_plain": minimum_detectable_lift(mean, sd, n),
        "mde_cuped": minimum_detectable_lift(mean, sd * np.sqrt(1 - rho**2), n),
        "n_needed_for_planted_lift_plain": sample_size_per_arm(mean, sd, 0.08),
        "n_needed_for_planted_lift_cuped": sample_size_per_arm(
            mean, sd * np.sqrt(1 - rho**2), 0.08
        ),
    }


def main() -> None:
    sims, n = 2000, 4800
    res = {
        "settings": {"sims": sims, "n_per_arm": n},
        "no_effect": fixed_horizon(sims, n, 0.0, seed=1),
        "lift_8pct": fixed_horizon(sims, n, 0.08, seed=2),
        "peeking_5_looks": peeking(sims, n, 5, seed=3),
        "fernwood": fernwood(),
    }
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "results.json").write_text(json.dumps(res, indent=2))
    json.dump(res, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
