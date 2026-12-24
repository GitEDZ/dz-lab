"""Each compiled metric must equal SQL written by hand against the marts.

If the layer and the hand-written SQL ever disagree, one of them has the wrong
definition, and that is exactly the bug a metrics layer exists to prevent.
"""

from __future__ import annotations

import duckdb
import pytest
from metrics_layer import WAREHOUSE, MetricsError, MetricsLayer, Query


@pytest.fixture(scope="module")
def con():
    if not WAREHOUSE.exists():
        pytest.skip("warehouse not built; run dbt build in projects/02-warehouse first")
    c = duckdb.connect(str(WAREHOUSE), read_only=True)
    yield c
    c.close()


@pytest.fixture(scope="module")
def layer():
    return MetricsLayer()


def one(con, sql):
    return con.execute(sql).fetchone()[0]


Y25 = {"start": "2025-01-01", "end": "2025-12-31"}


def test_net_revenue_matches_hand_sql(layer, con):
    _, rows = layer.run({"metrics": ["net_revenue"], **Y25}, con)
    hand = one(
        con,
        """select sum(subtotal - discount_amount) from marts.fct_orders
                       where status = 'completed' and year(order_date) = 2025""",
    )
    assert rows[0][0] == pytest.approx(hand)


def test_ratio_metric_matches_hand_sql(layer, con):
    _, rows = layer.run({"metrics": ["average_order_value", "cancel_rate"], **Y25}, con)
    aov = one(
        con,
        """select sum(net_revenue) / count(*) filter (where is_completed)
                      from marts.fct_orders where year(order_date) = 2025""",
    )
    cancel = one(
        con,
        """select count(*) filter (where status = 'cancelled') / count(*)
                         from marts.fct_orders where year(order_date) = 2025""",
    )
    assert rows[0] == pytest.approx((aov, cancel))


def test_group_by_joined_dimension(layer, con):
    _, rows = layer.run({"metrics": ["net_revenue"], "group_by": ["region"], **Y25}, con)
    hand = con.execute("""select c.region, sum(o.net_revenue) from marts.fct_orders o
                          join marts.dim_customers c using (customer_id)
                          where year(o.order_date) = 2025 group by 1 order by 1""").fetchall()
    assert [r[0] for r in rows] == [h[0] for h in hand]
    assert [r[1] for r in rows] == pytest.approx([h[1] for h in hand])


def test_metrics_from_two_models_line_up_by_month(layer, con):
    cols, rows = layer.run(
        {"metrics": ["net_revenue", "marketing_spend"], "grain": "month", **Y25}, con
    )
    assert cols == ["period", "net_revenue", "marketing_spend"]
    assert len(rows) == 12
    spend = one(con, "select sum(spend) from marts.fct_marketing_daily where year(day) = 2025")
    assert sum(r[2] for r in rows) == pytest.approx(spend)


def test_cac_by_channel_recovers_planted_truth(layer, con):
    _, rows = layer.run(
        {
            "metrics": ["customer_acquisition_cost"],
            "group_by": ["acquisition_channel"],
            "filters": [
                {
                    "dimension": "acquisition_channel",
                    "op": "in",
                    "value": ["search", "social", "email"],
                }
            ],
        },
        con,
    )
    got = dict(rows)
    for channel, planted in {"search": 40.0, "social": 65.0, "email": 15.0}.items():
        assert got[channel] == pytest.approx(planted, rel=0.05)


def test_item_sales_uses_price_paid_not_current_price(layer, con):
    _, rows = layer.run(
        {"metrics": ["item_sales"], "start": "2024-01-01", "end": "2024-12-31"}, con
    )
    naive = one(
        con,
        """select sum(l.quantity * p.current_list_price) from marts.fct_order_lines l
                        join marts.dim_products p using (product_id)
                        where l.status = 'completed' and year(l.order_date) = 2024""",
    )
    assert rows[0][0] < naive * 0.96  # the naive number is about 5% too high


def test_order_by_and_limit(layer, con):
    _, rows = layer.run(
        {
            "metrics": ["net_revenue"],
            "grain": "month",
            "order_by": "-net_revenue",
            "limit": 1,
            **Y25,
        },
        con,
    )
    assert len(rows) == 1 and rows[0][0].month == 12  # December is planted as the peak


@pytest.mark.parametrize(
    "bad, fragment",
    [
        ({"metrics": ["revenue"]}, "unknown metric"),
        ({"metrics": ["net_revenue"], "group_by": ["category"]}, "not available"),
        ({"metrics": ["net_revenue"], "grain": "fortnight"}, "grain"),
        ({"metrics": ["net_revenue"], "start": "last year"}, "YYYY-MM-DD"),
        ({"metrics": ["net_revenue"], "sql": "select 1"}, "unknown query keys"),
        ({"metrics": ["net_revenue"], "limit": 10**9}, "limit"),
        (
            {
                "metrics": ["net_revenue"],
                "filters": [{"dimension": "region", "op": "like", "value": "W%"}],
            },
            "op",
        ),
        ({"metrics": ["net_revenue", "units_sold"], "group_by": ["category"]}, "not available"),
    ],
)
def test_bad_requests_fail_loudly(layer, bad, fragment):
    with pytest.raises(MetricsError, match=fragment):
        layer.compile(Query.from_dict(bad))


def test_filter_values_cannot_inject_sql(layer, con):
    attack = "West' or 1=1 --"
    _, rows = layer.run(
        {
            "metrics": ["orders_placed"],
            "filters": [{"dimension": "region", "op": "=", "value": attack}],
        },
        con,
    )
    assert rows[0][0] == 0  # treated as a region name that matches nothing
