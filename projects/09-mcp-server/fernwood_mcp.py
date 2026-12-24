"""An MCP server that lets an AI assistant query Fernwood's metrics layer.

MCP (Model Context Protocol) is the standard way to hand tools to an AI assistant. This
server exposes four tools. The assistant can discover metrics and ask for numbers, but it
can never write SQL, touch raw tables or change data: every request goes through the
metrics layer from project 03, which validates it and writes the SQL itself.

    uv run python projects/09-mcp-server/fernwood_mcp.py      # serve over stdio
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "03-metrics-layer"))
from metrics_layer import WAREHOUSE, MetricsError, MetricsLayer, Query  # noqa: E402

MAX_ROWS = 200
layer = MetricsLayer()
mcp = MCPServer(
    "fernwood-metrics",
    instructions=(
        "Governed business metrics for Fernwood Goods (data covers 2024-01-01 to 2025-12-31). "
        "Call list_metrics first. Answer number questions with query_metrics only; if no "
        "metric fits, say so instead of estimating."
    ),
)


def _connect() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(WAREHOUSE), read_only=True)


@mcp.tool()
def list_metrics() -> list[dict]:
    """List every available metric with its business definition and the dimensions it can
    be sliced or filtered by. Call this before query_metrics."""
    return layer.catalog()


@mcp.tool()
def describe_metric(metric: str) -> dict:
    """Return one metric's definition, its dimensions, and an example query."""
    try:
        dims = layer.dimensions_for(metric)
    except MetricsError as e:
        raise ToolError(str(e)) from e
    m = layer.metrics[metric]
    descriptions = layer.dimension_descriptions()
    return {
        "metric": metric,
        "description": m["description"],
        "format": m["format"],
        "kind": "ratio of two metrics" if m.get("type") == "ratio" else "measure",
        "dimensions": {d: descriptions[d] for d in dims},
        "example": {
            "metrics": [metric],
            "grain": "month",
            "start": "2025-01-01",
            "end": "2025-12-31",
        },
    }


@mcp.tool()
def list_dimension_values(dimension: str) -> list[str]:
    """List the values a dimension can take, so filters use exact spellings."""
    for model in layer.models.values():
        if dimension in model["dimensions"]:
            expr, joins = model["dimensions"][dimension]["expr"], ""
            for alias, j in (model.get("joins") or {}).items():
                if f"{alias}." in expr:
                    joins = (
                        f" left join {j['table']} {alias} on base.{j['key']} = {alias}.{j['key']}"
                    )
            sql = (
                f"select distinct {expr} as v from {model['table']} base{joins} order by 1 limit 50"
            )
            with _connect() as con:
                return [str(r[0]) for r in con.execute(sql).fetchall() if r[0] is not None]
    known = sorted(layer.dimension_descriptions())
    raise ToolError(f"unknown dimension '{dimension}'; available: {known}")


@mcp.tool()
def query_metrics(
    metrics: list[str],
    group_by: list[str] | None = None,
    grain: str | None = None,
    start: str | None = None,
    end: str | None = None,
    filters: list[dict] | None = None,
    order_by: str | None = None,
    limit: int | None = None,
) -> dict:
    """Get metric values. metrics: names from list_metrics. group_by: dimension names.
    grain: day, week, month, quarter or year (adds a 'period' column). start, end:
    YYYY-MM-DD, inclusive. filters: [{"dimension": d, "op": "=", "!=", "in" or "not in",
    "value": v}]. order_by: an output column, "-" prefix for descending. limit: max rows.
    Returns columns, rows, and the SQL that ran so the answer can be audited."""
    try:
        q = Query.from_dict(
            {
                k: v
                for k, v in {
                    "metrics": metrics,
                    "group_by": group_by,
                    "grain": grain,
                    "start": start,
                    "end": end,
                    "filters": filters,
                    "order_by": order_by,
                    "limit": limit,
                }.items()
                if v is not None
            }
        )
        sql = layer.compile(q)
    except MetricsError as e:
        raise ToolError(str(e)) from e
    with _connect() as con:
        cur = con.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS + 1)
    return {
        "columns": columns,
        "rows": [
            [v if isinstance(v, int | float | str | bool) or v is None else str(v) for v in r]
            for r in rows[:MAX_ROWS]
        ],
        "row_count": min(len(rows), MAX_ROWS),
        "truncated": len(rows) > MAX_ROWS,
        "sql": sql,
    }


if __name__ == "__main__":
    mcp.run()
