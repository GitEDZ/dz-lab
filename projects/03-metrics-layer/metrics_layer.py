"""A small metrics layer: metric definitions in YAML, compiled to SQL.

You ask for a metric by name ("net_revenue by region for 2025"). The layer looks up
the definition, writes the SQL, and runs it. The asker never writes a join, a status
filter or a revenue formula, so they cannot get those wrong.

    uv run python projects/03-metrics-layer/metrics_layer.py --list
    uv run python projects/03-metrics-layer/metrics_layer.py \
        --query '{"metrics": ["net_revenue"], "group_by": ["region"], "start": "2025-01-01"}'
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import duckdb
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = Path(os.environ.get("DZ_LAB_ROOT", HERE.parents[1]))
WAREHOUSE = REPO_ROOT / "data" / "warehouse.duckdb"
GRAINS = ("day", "week", "month", "quarter", "year")
OPS = ("=", "!=", "in", "not in")
QUERY_KEYS = {"metrics", "group_by", "grain", "start", "end", "filters", "order_by", "limit"}
MAX_LIMIT = 10_000


class MetricsError(ValueError):
    """Raised for any request the layer cannot answer. The message says what is allowed."""


@dataclass(frozen=True)
class Query:
    metrics: list[str]
    group_by: list[str] = field(default_factory=list)
    grain: str | None = None
    start: str | None = None  # inclusive, YYYY-MM-DD
    end: str | None = None  # inclusive, YYYY-MM-DD
    filters: list[dict] = field(default_factory=list)
    order_by: str | None = None  # an output column; prefix with "-" for descending
    limit: int | None = None

    @classmethod
    def from_dict(cls, d: dict) -> Query:
        if not isinstance(d, dict):
            raise MetricsError("query must be a JSON object")
        unknown = set(d) - QUERY_KEYS
        if unknown:
            raise MetricsError(
                f"unknown query keys {sorted(unknown)}; allowed: {sorted(QUERY_KEYS)}"
            )
        if not d.get("metrics"):
            raise MetricsError("query needs at least one metric")
        return cls(
            metrics=list(d["metrics"]),
            group_by=list(d.get("group_by") or []),
            grain=d.get("grain"),
            start=d.get("start"),
            end=d.get("end"),
            filters=list(d.get("filters") or []),
            order_by=d.get("order_by"),
            limit=d.get("limit"),
        )


class MetricsLayer:
    def __init__(self, path: Path = HERE / "metrics.yml") -> None:
        spec = yaml.safe_load(path.read_text())
        self.models: dict = spec["models"]
        self.metrics: dict = spec["metrics"]

    # ---- catalog: what an asker (human or AI) is allowed to request ----------------

    def base_measures(self, metric: str) -> list[str]:
        if metric not in self.metrics:
            raise MetricsError(f"unknown metric '{metric}'; available: {sorted(self.metrics)}")
        m = self.metrics[metric]
        if m.get("type") == "ratio":
            return [m["numerator"], m["denominator"]]
        return [metric]

    def dimensions_for(self, metric: str) -> list[str]:
        """Dimensions valid for a metric. A ratio can only use dimensions both sides share."""
        sets = [
            set(self.models[self.metrics[b]["model"]]["dimensions"])
            for b in self.base_measures(metric)
        ]
        return sorted(set.intersection(*sets))

    def catalog(self) -> list[dict]:
        return [
            {
                "metric": name,
                "description": m["description"],
                "format": m["format"],
                "dimensions": self.dimensions_for(name),
            }
            for name, m in self.metrics.items()
        ]

    def dimension_descriptions(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for model in self.models.values():
            for name, d in model["dimensions"].items():
                out.setdefault(name, d["description"])
        return dict(sorted(out.items()))

    # ---- compiler -----------------------------------------------------------------

    def compile(self, q: Query) -> str:
        self._validate_shape(q)
        requested = list(dict.fromkeys(q.metrics))
        by_model: dict[str, list[str]] = {}
        for metric in requested:
            for base in self.base_measures(metric):
                bucket = by_model.setdefault(self.metrics[base]["model"], [])
                if base not in bucket:
                    bucket.append(base)

        used_dims = list(dict.fromkeys(q.group_by + [f["dimension"] for f in q.filters]))
        for model_name in by_model:
            available = self.models[model_name]["dimensions"]
            for dim in used_dims:
                if dim not in available:
                    raise MetricsError(
                        f"dimension '{dim}' is not available for "
                        f"{by_model[model_name]}; available: {sorted(available)}"
                    )

        keys = (["period"] if q.grain else []) + q.group_by
        ctes = [self._model_cte(name, measures, q) for name, measures in by_model.items()]
        names = [f"m_{n}" for n in by_model]
        if len(names) == 1:
            source = names[0]
        elif keys:
            source = names[0] + "".join(
                f"\nfull join {n} using ({', '.join(keys)})" for n in names[1:]
            )
        else:
            source = names[0] + "".join(f"\ncross join {n}" for n in names[1:])

        select = list(keys)
        for metric in requested:
            m = self.metrics[metric]
            if m.get("type") == "ratio":
                select.append(f"{m['numerator']} / nullif({m['denominator']}, 0) as {metric}")
            else:
                select.append(metric)

        sql = "with " + ",\n".join(ctes) + "\nselect " + ", ".join(select) + f"\nfrom {source}"
        outputs = keys + requested
        if q.order_by:
            col, desc = q.order_by.lstrip("-"), q.order_by.startswith("-")
            if col not in outputs:
                raise MetricsError(f"order_by '{col}' is not an output column; outputs: {outputs}")
            sql += f"\norder by {col}{' desc' if desc else ''} nulls last"
        elif keys:
            sql += "\norder by " + ", ".join(keys)
        if q.limit is not None:
            sql += f"\nlimit {q.limit}"
        return sql

    def _validate_shape(self, q: Query) -> None:
        if q.grain is not None and q.grain not in GRAINS:
            raise MetricsError(f"grain '{q.grain}' not allowed; use one of {GRAINS}")
        for bound in (q.start, q.end):
            if bound is not None:
                try:
                    date.fromisoformat(str(bound))
                except ValueError as e:
                    raise MetricsError(f"date '{bound}' must be YYYY-MM-DD") from e
        if q.limit is not None and not (isinstance(q.limit, int) and 1 <= q.limit <= MAX_LIMIT):
            raise MetricsError(f"limit must be an integer from 1 to {MAX_LIMIT}")
        for f in q.filters:
            if not isinstance(f, dict) or set(f) != {"dimension", "op", "value"}:
                raise MetricsError("each filter needs exactly: dimension, op, value")
            if f["op"] not in OPS:
                raise MetricsError(f"filter op '{f['op']}' not allowed; use one of {OPS}")

    def _model_cte(self, model_name: str, measures: list[str], q: Query) -> str:
        model = self.models[model_name]
        dims = model["dimensions"]
        time_col = f"base.{model['time']}"
        select, where, used_exprs = [], [], []
        if q.grain:
            select.append(f"cast(date_trunc('{q.grain}', {time_col}) as date) as period")
        for dim in q.group_by:
            select.append(f"{dims[dim]['expr']} as {dim}")
            used_exprs.append(dims[dim]["expr"])
        for name in measures:
            select.append(f"{self.metrics[name]['expr']} as {name}")
        if q.start:
            where.append(f"{time_col} >= date '{q.start}'")
        if q.end:
            where.append(f"{time_col} <= date '{q.end}'")
        for f in q.filters:
            expr = dims[f["dimension"]]["expr"]
            used_exprs.append(expr)
            where.append(f"{expr} {_render_condition(f['op'], f['value'])}")

        joins = ""
        for alias, j in (model.get("joins") or {}).items():
            if any(re.search(rf"\b{alias}\.", e) for e in used_exprs):
                joins += (
                    f"\n  left join {j['table']} {alias} on base.{j['key']} = {alias}.{j['key']}"
                )
        sql = f"m_{model_name} as (\n  select " + ", ".join(select)
        sql += f"\n  from {model['table']} base{joins}"
        if where:
            sql += "\n  where " + " and ".join(where)
        n_keys = (1 if q.grain else 0) + len(q.group_by)
        if n_keys:
            sql += "\n  group by " + ", ".join(str(i) for i in range(1, n_keys + 1))
        return sql + "\n)"

    # ---- run ----------------------------------------------------------------------

    def run(self, q: Query | dict, con: duckdb.DuckDBPyConnection | None = None):
        """Compile and execute. Returns (columns, rows)."""
        if isinstance(q, dict):
            q = Query.from_dict(q)
        sql = self.compile(q)
        own = con is None
        con = con or duckdb.connect(str(WAREHOUSE), read_only=True)
        try:
            cur = con.execute(sql)
            return [d[0] for d in cur.description], cur.fetchall()
        finally:
            if own:
                con.close()


def _literal(value) -> str:
    """Render a filter value as a SQL literal. Values never reach SQL unquoted."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    raise MetricsError(f"filter value {value!r} must be a string, number or boolean")


def _render_condition(op: str, value) -> str:
    if op in ("in", "not in"):
        if not isinstance(value, list) or not value:
            raise MetricsError(f"filter op '{op}' needs a non-empty list value")
        return f"{op} (" + ", ".join(_literal(v) for v in value) + ")"
    if isinstance(value, list):
        raise MetricsError(f"filter op '{op}' needs a single value, not a list")
    return f"{op} {_literal(value)}"


def main() -> None:
    ap = argparse.ArgumentParser(description="Query the Fernwood metrics layer.")
    ap.add_argument("--list", action="store_true", help="show every metric and its dimensions")
    ap.add_argument("--query", help="a query as JSON")
    ap.add_argument("--sql-only", action="store_true", help="print the SQL, do not run it")
    args = ap.parse_args()
    layer = MetricsLayer()
    try:
        if args.list or not args.query:
            for row in layer.catalog():
                print(f"{row['metric']:28s} {row['description']}")
                print(f"{'':28s} slice by: {', '.join(row['dimensions'])}")
            return
        q = Query.from_dict(json.loads(args.query))
        sql = layer.compile(q)
        print(sql, "\n")
        if not args.sql_only:
            cols, rows = layer.run(q)
            print(" | ".join(cols))
            for r in rows:
                print(" | ".join(str(v) for v in r))
    except MetricsError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
