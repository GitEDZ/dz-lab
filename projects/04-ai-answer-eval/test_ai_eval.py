"""The grader itself has to be right before any model is graded with it."""

from __future__ import annotations

import pytest
from ai_eval import RAW, WAREHOUSE, Scorer, load_questions, raw_connection, run_model_sql


@pytest.fixture(scope="module")
def scorer():
    if not WAREHOUSE.exists() or not (RAW / "orders.parquet").exists():
        pytest.skip("data not built; run projects 01 and 02 first")
    return Scorer()


def test_every_question_is_answerable_through_the_metrics_layer(scorer):
    for q in load_questions():
        r = scorer.score("metrics", {"id": q["id"], "query": q["reference_query"]})
        assert r["outcome"] == "correct", (q["id"], r)


def test_every_gold_query_passes_as_a_marts_answer(scorer):
    for q in load_questions():
        r = scorer.score("marts_sql", {"id": q["id"], "sql": q["gold_sql"]})
        assert r["outcome"] == "correct", (q["id"], r)


CAREFUL = """
with o as (select * from orders
           qualify row_number() over (partition by order_id order by ordered_at) = 1)
select sum(subtotal - discount_amount) from o
where status = 'completed' and ordered_at >= '2025-01-01' and ordered_at < '2026-01-01'
"""


def test_careful_raw_sql_is_graded_correct(scorer):
    assert scorer.score("raw_sql", {"id": "q01", "sql": CAREFUL})["outcome"] == "correct"


@pytest.mark.parametrize(
    "sql, cause",
    [
        (
            "select sum(subtotal - discount_amount) from orders where status = 'completed' "
            "and year(ordered_at) = 2025",
            "duplicate rows counted",
        ),
        (
            "select sum(order_total) from (select distinct * from orders) "
            "where status = 'completed' and year(ordered_at) = 2025",
            "shipping counted as revenue",
        ),
        (
            "select sum(order_total) from orders where year(ordered_at) = 2025",
            "duplicate rows counted + cancelled or refunded orders included + "
            "shipping counted as revenue",
        ),
    ],
)
def test_wrong_answers_are_attributed_to_the_right_trap(scorer, sql, cause):
    r = scorer.score("raw_sql", {"id": "q01", "sql": sql})
    assert (r["outcome"], r["cause"]) == ("wrong", cause)


def test_current_price_trap_is_attributed(scorer):
    sql = """select sum(i.quantity * p.unit_price) from order_items i
             join products p using (product_id)
             join (select distinct * from orders) o using (order_id)
             where p.category = 'Bedding' and o.status = 'completed'
               and year(o.ordered_at) = 2024"""
    r = scorer.score("raw_sql", {"id": "q06", "sql": sql})
    assert (r["outcome"], r["cause"]) == ("wrong", "today's price used for past sales")


@pytest.mark.parametrize(
    "sql",
    [
        "drop table orders",
        "select 1; select 2",
        "copy orders to '/tmp/x.csv'",
        "select * from read_csv('/etc/passwd')",
    ],
)
def test_unsafe_sql_is_refused(sql):
    with pytest.raises(Exception):  # noqa: B017
        run_model_sql(raw_connection(), sql)


def test_bad_metrics_request_is_a_loud_failure(scorer):
    r = scorer.score("metrics", {"id": "q01", "query": {"metrics": ["revenue"]}})
    assert r["outcome"] == "rejected"
