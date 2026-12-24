"""Drive the server through a real MCP client, in process, the way an assistant would."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from ai_eval import Scorer, is_correct, load_questions
from fernwood_mcp import MAX_ROWS, mcp
from mcp import Client
from metrics_layer import WAREHOUSE, MetricsLayer

pytestmark = pytest.mark.skipif(not WAREHOUSE.exists(), reason="warehouse not built")
RECORDED = Path(__file__).resolve().parents[1] / "04-ai-answer-eval" / "responses"


def call(tool: str, args: dict | None = None):
    async def go():
        async with Client(mcp) as client:
            return await client.call_tool(tool, args or {})

    return asyncio.run(go())


def payload(result) -> dict | list:
    return (
        json.loads(result.content[0].text)
        if len(result.content) == 1
        else [c.text for c in result.content]
    )


def test_server_offers_exactly_four_read_only_tools():
    async def go():
        async with Client(mcp) as client:
            return [t.name for t in (await client.list_tools()).tools]

    assert sorted(asyncio.run(go())) == [
        "describe_metric",
        "list_dimension_values",
        "list_metrics",
        "query_metrics",
    ]


def test_query_through_mcp_matches_the_metrics_layer():
    args = {"metrics": ["net_revenue"], "start": "2025-01-01", "end": "2025-12-31"}
    got = payload(call("query_metrics", args))
    _, rows = MetricsLayer().run(args)
    assert got["rows"][0][0] == pytest.approx(rows[0][0])
    assert "marts.fct_orders" in got["sql"]  # the SQL is returned for audit


def test_a_bad_request_comes_back_as_an_error_the_model_can_act_on():
    r = call("query_metrics", {"metrics": ["revenue"]})
    assert r.is_error and "available" in r.content[0].text


def test_large_results_are_capped():
    got = payload(call("query_metrics", {"metrics": ["orders_placed"], "grain": "day"}))
    assert got["row_count"] == MAX_ROWS and got["truncated"] is True


def test_dimension_values_are_listed_for_exact_filtering():
    assert payload(call("list_dimension_values", {"dimension": "region"})) == [
        "Central",
        "East",
        "South",
        "West",
    ]


def test_requests_a_model_actually_wrote_get_the_right_answers_through_mcp():
    """Replay the 75 metric requests recorded in project 04 through the MCP tool."""
    files = sorted(RECORDED.glob("*/metrics__t*.json"))
    if not files:
        pytest.skip("no recorded requests")
    scorer = Scorer()
    questions = {q["id"]: q for q in load_questions()}

    async def go():
        right = total = 0
        async with Client(mcp) as client:
            for f in files:
                for a in json.loads(f.read_text()):
                    r = await client.call_tool("query_metrics", a["query"])
                    rows = [tuple(x) for x in json.loads(r.content[0].text)["rows"]]
                    q = questions[a["id"]]
                    gold = scorer.gold[a["id"]]
                    if q["kind"] == "label" and q["label"] == "month":
                        gold = (gold[0], gold[1])
                        rows = [tuple(str(v) for v in rows[0][:1]) + rows[0][1:]] if rows else rows
                    right += is_correct(q, rows, gold)
                    total += 1
        return right, total

    right, total = asyncio.run(go())
    assert total == 75 and right == total
