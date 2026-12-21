"""Generate Fernwood Goods: a fictional online home-goods retailer.

Every later project in dz-lab reads this data. The point of generating it
ourselves is that we PLANT the truths (seasonality, an experiment lift, churn
drivers, channel acquisition costs, data-quality traps) and write them to
truths.json. Later projects are graded against that answer key, so "is the
model right?" has a checkable answer instead of an opinion.

Run:  uv run python projects/01-fernwood-world/fernwood_world.py
Output: data/raw/*.parquet and data/raw/truths.json (git-ignored, rebuildable)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO_ROOT / "data" / "raw"


@dataclass(frozen=True)
class Truths:
    """The answer key. Every number here is planted on purpose."""

    seed: int = 42
    start: str = "2024-01-01"
    end: str = "2025-12-31"
    # demand shape
    weekend_multiplier: float = 1.20  # Sat/Sun purchase rate vs weekday
    december_multiplier: float = 1.40  # December purchase rate vs base month
    november_multiplier: float = 1.15
    annual_growth: float = 0.15  # marketing spend grows 15% per year
    # customers
    base_daily_purchase_rate: float = 1 / 45  # median active customer
    purchase_rate_sigma: float = 0.6  # lognormal spread across customers
    lapse_daily_hazard: float = 0.0020  # non-subscribers going quiet forever
    # subscription (Fernwood Plus)
    plus_join_prob_per_order: float = 0.05
    plus_purchase_multiplier: float = 1.30
    plus_monthly_churn_base: float = 0.03
    plus_monthly_churn_per_recent_ticket: float = 0.04  # ticket in last 30 days
    plus_lapse_daily_hazard: float = 0.0008
    plus_monthly_fee: float = 9.0
    # acquisition: paid channels convert spend to signups at a fixed CAC
    cac: dict = field(default_factory=lambda: {"search": 40.0, "social": 65.0, "email": 15.0})
    base_daily_spend: dict = field(
        default_factory=lambda: {"search": 400.0, "social": 300.0, "email": 60.0}
    )
    organic_daily_signups: dict = field(default_factory=lambda: {"direct": 4.0, "referral": 2.0})
    # experiment: free shipping
    experiment_name: str = "free_ship_2025"
    experiment_start: str = "2025-06-01"
    experiment_end: str = "2025-07-31"
    experiment_lift: float = 0.08  # relative lift in purchase rate, treatment
    # orders
    shipping_fee: float = 6.99
    free_shipping_threshold: float = 75.0
    ticket_prob_per_order: float = 0.06
    cancel_rate: float = 0.03
    refund_rate: float = 0.02
    # data-quality traps (a careless query gets these wrong)
    duplicate_order_row_rate: float = 0.004  # raw export repeats some rows
    price_increase_date: str = "2025-01-01"
    price_increase: float = 0.05  # products table shows CURRENT price only


CATEGORIES = {
    "Kitchen": [
        "Chef Knife",
        "Cast Iron Skillet",
        "Cutting Board",
        "Pour-Over Kettle",
        "Mixing Bowl Set",
        "Spice Rack",
        "Dutch Oven",
        "Utensil Crock",
    ],
    "Bedding": [
        "Linen Sheet Set",
        "Down Pillow",
        "Wool Throw",
        "Duvet Cover",
        "Weighted Blanket",
        "Mattress Topper",
        "Quilt",
    ],
    "Decor": [
        "Ceramic Vase",
        "Wall Mirror",
        "Table Lamp",
        "Picture Frame Set",
        "Candle Trio",
        "Woven Basket",
        "Area Rug",
        "Planter",
    ],
    "Bath": [
        "Bath Towel Set",
        "Bath Mat",
        "Shower Curtain",
        "Soap Dispenser",
        "Robe",
        "Vanity Tray",
    ],
    "Outdoor": [
        "Patio Lantern",
        "Outdoor Cushion",
        "Planter Box",
        "Hammock",
        "Fire Pit Cover",
        "String Lights",
    ],
}
PRICE_RANGE = {
    "Kitchen": (18, 160),
    "Bedding": (35, 220),
    "Decor": (15, 180),
    "Bath": (12, 90),
    "Outdoor": (20, 200),
}
REGIONS = ["West", "Central", "East", "South"]
TICKET_TYPES = ["late_delivery", "damaged_item", "wrong_item", "billing", "other"]


def month_multiplier(t: Truths, months: np.ndarray) -> np.ndarray:
    m = np.ones_like(months, dtype=float)
    m[months == 11] = t.november_multiplier
    m[months == 12] = t.december_multiplier
    return m


def build_products(t: Truths, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    pid = 1
    for cat, names in CATEGORIES.items():
        lo, hi = PRICE_RANGE[cat]
        for name in names:
            price_2024 = round(float(rng.uniform(lo, hi)), 2)
            margin = float(rng.uniform(0.35, 0.60))
            rows.append(
                {
                    "product_id": pid,
                    "product_name": name,
                    "category": cat,
                    "price_2024": price_2024,
                    "unit_cost": round(price_2024 * (1 - margin), 2),
                }
            )
            pid += 1
    df = pd.DataFrame(rows)
    df["unit_price"] = (df["price_2024"] * (1 + t.price_increase)).round(2)
    df["popularity"] = rng.dirichlet(np.ones(len(df)) * 0.8)
    return df


def simulate(t: Truths) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(t.seed)
    days = pd.date_range(t.start, t.end, freq="D")
    products = build_products(t, rng)
    exp_start, exp_end = pd.Timestamp(t.experiment_start), pd.Timestamp(t.experiment_end)
    price_change = pd.Timestamp(t.price_increase_date)

    # growable customer state (preallocated)
    cap = 40_000
    signup_day = np.full(cap, -1)
    channel = np.empty(cap, dtype=object)
    region = np.empty(cap, dtype=object)
    rate = np.zeros(cap)
    active = np.zeros(cap, dtype=bool)
    is_plus = np.zeros(cap, dtype=bool)
    plus_start = np.full(cap, -1)
    has_ordered = np.zeros(cap, dtype=bool)
    last_ticket_day = np.full(cap, -10_000)
    variant = np.full(cap, "", dtype=object)
    n = 0

    orders, items, tickets, subs, spend_rows, assignments = [], [], [], [], [], []
    order_id = 100_000
    ticket_id = 1
    prod_ids = products["product_id"].to_numpy()
    prod_p = products["popularity"].to_numpy()
    price_2024 = products.set_index("product_id")["price_2024"].to_dict()

    for d_idx, day in enumerate(days):
        years = d_idx / 365.0
        season = month_multiplier(t, np.array([day.month]))[0]
        weekend = t.weekend_multiplier if day.day_of_week >= 5 else 1.0

        # --- acquisition ---------------------------------------------------
        new_by_channel = {}
        for ch, base in t.base_daily_spend.items():
            spend = base * (1 + t.annual_growth) ** years * season * rng.uniform(0.85, 1.15)
            spend_rows.append({"spend_date": day.date(), "channel": ch, "spend": round(spend, 2)})
            new_by_channel[ch] = rng.poisson(spend / t.cac[ch])
        for ch, lam in t.organic_daily_signups.items():
            new_by_channel[ch] = rng.poisson(lam * (1 + t.annual_growth) ** years)
        for ch, k in new_by_channel.items():
            if k == 0:
                continue
            sl = slice(n, n + k)
            signup_day[sl] = d_idx
            channel[sl] = ch
            region[sl] = rng.choice(REGIONS, size=k, p=[0.30, 0.20, 0.30, 0.20])
            rate[sl] = t.base_daily_purchase_rate * rng.lognormal(0, t.purchase_rate_sigma, k)
            active[sl] = True
            n += k

        # --- experiment assignment on its first day -------------------------
        if day == exp_start:
            eligible = np.flatnonzero(active[:n])
            coin = rng.random(eligible.size) < 0.5
            variant[eligible[coin]] = "treatment"
            variant[eligible[~coin]] = "control"
            for cid, v in zip(eligible, np.where(coin, "treatment", "control"), strict=True):
                assignments.append(
                    {
                        "customer_id": int(cid) + 1,
                        "experiment": t.experiment_name,
                        "variant": v,
                        "assigned_date": day.date(),
                    }
                )
        in_exp = exp_start <= day <= exp_end

        # --- purchases --------------------------------------------------------
        idx = np.flatnonzero(active[:n])
        p = rate[idx] * season * weekend
        p = np.where(is_plus[idx], p * t.plus_purchase_multiplier, p)
        if in_exp:
            p = np.where(variant[idx] == "treatment", p * (1 + t.experiment_lift), p)
        buyers = idx[rng.random(idx.size) < np.clip(p, 0, 1)]
        for cid in buyers:
            order_id += 1
            n_lines = 1 + rng.poisson(0.6)
            chosen = rng.choice(prod_ids, size=n_lines, replace=False, p=prod_p)
            subtotal = 0.0
            for line, pid in enumerate(chosen, start=1):
                qty = 1 + rng.poisson(0.25)
                unit = price_2024[pid] * (1 + t.price_increase if day >= price_change else 1)
                unit = round(unit, 2)
                subtotal += unit * qty
                items.append(
                    {
                        "order_id": order_id,
                        "line_number": line,
                        "product_id": int(pid),
                        "quantity": int(qty),
                        "unit_price": unit,
                    }
                )
            code, disc = None, 0.0
            if not has_ordered[cid] and rng.random() < 0.6:
                code, disc = "WELCOME10", 0.10
            elif day.month in (11, 12) and rng.random() < 0.35:
                code, disc = "SEASON15", 0.15
            discount = round(subtotal * disc, 2)
            free_ship = (
                is_plus[cid]
                or subtotal - discount >= t.free_shipping_threshold
                or (in_exp and variant[cid] == "treatment")
            )
            ship = 0.0 if free_ship else t.shipping_fee
            r = rng.random()
            status = (
                "cancelled"
                if r < t.cancel_rate
                else ("refunded" if r < t.cancel_rate + t.refund_rate else "completed")
            )
            ts = day + pd.Timedelta(seconds=int(rng.integers(6 * 3600, 23 * 3600)))
            orders.append(
                {
                    "order_id": order_id,
                    "customer_id": int(cid) + 1,
                    "ordered_at": ts,
                    "status": status,
                    "discount_code": code,
                    "subtotal": round(subtotal, 2),
                    "discount_amount": discount,
                    "shipping_fee": ship,
                    "order_total": round(subtotal - discount + ship, 2),
                }
            )
            has_ordered[cid] = True
            if rng.random() < t.ticket_prob_per_order:
                tickets.append(
                    {
                        "ticket_id": ticket_id,
                        "customer_id": int(cid) + 1,
                        "order_id": order_id,
                        "opened_at": ts + pd.Timedelta(days=int(rng.integers(1, 8))),
                        "ticket_type": str(rng.choice(TICKET_TYPES)),
                    }
                )
                ticket_id += 1
                last_ticket_day[cid] = d_idx + 3
            joins = rng.random() < t.plus_join_prob_per_order
            if not is_plus[cid] and status == "completed" and joins:
                is_plus[cid] = True
                plus_start[cid] = d_idx

        # --- subscription churn: checked on each monthly anniversary ----------
        plus_idx = np.flatnonzero(is_plus[:n])
        tenure = d_idx - plus_start[plus_idx]
        anniv = plus_idx[(tenure % 30 == 0) & (tenure > 0)]
        if anniv.size:
            recent = (d_idx - last_ticket_day[anniv]) <= 30
            hz = t.plus_monthly_churn_base + recent * t.plus_monthly_churn_per_recent_ticket
            leave = anniv[rng.random(anniv.size) < hz]
            for cid in leave:
                subs.append(
                    {
                        "customer_id": int(cid) + 1,
                        "plan": "plus",
                        "started_on": days[plus_start[cid]].date(),
                        "ended_on": day.date(),
                    }
                )
                is_plus[cid] = False
                plus_start[cid] = -1

        # --- lapse (customer goes quiet for good) ----------------------------
        idx = np.flatnonzero(active[:n])
        hz = np.where(is_plus[idx], t.plus_lapse_daily_hazard, t.lapse_daily_hazard)
        gone = idx[rng.random(idx.size) < hz]
        active[gone] = False
        for cid in gone[is_plus[gone]]:
            subs.append(
                {
                    "customer_id": int(cid) + 1,
                    "plan": "plus",
                    "started_on": days[plus_start[cid]].date(),
                    "ended_on": day.date(),
                }
            )
        is_plus[gone] = False

    for cid in np.flatnonzero(is_plus[:n]):  # still subscribed at the end
        subs.append(
            {
                "customer_id": int(cid) + 1,
                "plan": "plus",
                "started_on": days[plus_start[cid]].date(),
                "ended_on": None,
            }
        )

    customers = pd.DataFrame(
        {
            "customer_id": np.arange(1, n + 1),
            "signup_date": [days[i].date() for i in signup_day[:n]],
            "region": region[:n],
            "acquisition_channel": channel[:n],
        }
    )
    orders_df = pd.DataFrame(orders)
    dupes = orders_df.sample(frac=t.duplicate_order_row_rate, random_state=t.seed)
    orders_raw = pd.concat([orders_df, dupes]).sort_values("ordered_at").reset_index(drop=True)

    subs_df = pd.DataFrame(subs).sort_values(["customer_id", "started_on"]).reset_index(drop=True)
    subs_df.insert(0, "subscription_id", np.arange(1, len(subs_df) + 1))
    subs_df["monthly_fee"] = t.plus_monthly_fee

    return {
        "customers": customers,
        "products": products.drop(columns=["popularity", "price_2024"]),
        "orders": orders_raw,
        "order_items": pd.DataFrame(items),
        "subscriptions": subs_df,
        "support_tickets": pd.DataFrame(tickets),
        "marketing_spend": pd.DataFrame(spend_rows),
        "experiment_assignments": pd.DataFrame(assignments),
    }


def write(tables: dict[str, pd.DataFrame], t: Truths, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_parquet(out / f"{name}.parquet", index=False)
    (out / "truths.json").write_text(json.dumps(asdict(t), indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    t = Truths(seed=args.seed)
    tables = simulate(t)
    write(tables, t, args.out)
    for name, df in tables.items():
        print(f"{name:24s} {len(df):>8,d} rows")


if __name__ == "__main__":
    main()
