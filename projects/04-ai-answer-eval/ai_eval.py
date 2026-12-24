"""Does a metrics layer make AI answers right? Measure it.

The same 15 business questions go to a model under four setups ("arms"):

  raw_sql           the raw exports and their schema; the model writes SQL
  raw_sql_glossary  same, plus the business definitions written out in words
  marts_sql         the cleaned, documented warehouse tables; the model writes SQL
  metrics           the metrics layer; the model picks a metric, the layer writes the SQL

Every answer is executed and compared with an answer key. Wrong answers from the raw
arms are then explained automatically: the model's own SQL is re-run on copies of the
data with one planted trap removed. If removing the duplicates makes the answer right,
the duplicates were the cause.

    uv run python projects/04-ai-answer-eval/ai_eval.py prompts   # write the four prompts
    uv run python projects/04-ai-answer-eval/ai_eval.py score     # grade responses/, write results/
    uv run --with anthropic python projects/04-ai-answer-eval/ai_eval.py run --model <id> --trials 5
"""

from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import os
import re
import sys
import threading
from collections import Counter, defaultdict
from pathlib import Path

import duckdb
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = Path(os.environ.get("DZ_LAB_ROOT", HERE.parents[1]))
sys.path.insert(0, str(HERE.parent / "03-metrics-layer"))
from metrics_layer import WAREHOUSE, MetricsError, MetricsLayer, Query  # noqa: E402

RAW = REPO_ROOT / "data" / "raw"
RAW_TABLES = [
    "customers",
    "products",
    "orders",
    "order_items",
    "subscriptions",
    "support_tickets",
    "marketing_spend",
    "experiment_assignments",
]
MART_TABLES = [
    "fct_orders",
    "fct_order_lines",
    "fct_marketing_daily",
    "fct_subscriptions",
    "fct_support_tickets",
    "dim_customers",
    "dim_products",
]
ARMS = ["raw_sql", "raw_sql_glossary", "marts_sql", "metrics"]
REL_TOL = 1e-3
TIMEOUT_S = 20

FIXES = {
    "dedup": "duplicate rows counted",
    "completed_only": "cancelled or refunded orders included",
    "no_shipping": "shipping counted as revenue",
    "hist_price": "today's price used for past sales",
}

MART_NOTES = {
    "fct_orders": "One row per order (duplicates already removed).",
    "fct_orders.net_revenue": "subtotal minus discount on completed orders; 0 for other statuses",
    "fct_orders.cogs": "cost of goods on completed orders; 0 for other statuses",
    "fct_orders.is_first_order": "true when it is the customer's first ever order, any status",
    "fct_order_lines": "One row per order line.",
    "fct_order_lines.price_paid": "unit price actually paid on that order",
    "fct_order_lines.line_amount": "quantity x price_paid, before order-level discounts",
    "fct_marketing_daily": "One row per day and channel: paid spend and customer signups.",
    "fct_subscriptions": "One row per Fernwood Plus subscription.",
    "fct_support_tickets": "One row per support ticket.",
    "dim_customers": "One row per customer.",
    "dim_products": "One row per product.",
    "dim_products.current_list_price": "today's list price; past orders may have paid less",
}


def load_questions() -> list[dict]:
    return yaml.safe_load((HERE / "questions.yml").read_text())["questions"]


# ---- databases ---------------------------------------------------------------------


def raw_connection(fixes: frozenset[str] = frozenset()) -> duckdb.DuckDBPyConnection:
    """The raw exports in memory. `fixes` removes planted traps for counterfactual runs."""
    con = duckdb.connect(":memory:")
    for t in RAW_TABLES:
        src = f"read_parquet('{(RAW / t).as_posix()}.parquet')"
        if t == "orders":
            sel = "*"
            if "no_shipping" in fixes:
                sel = (
                    "* replace (0.0 as shipping_fee, "
                    "round(subtotal - discount_amount, 2) as order_total)"
                )
            sql = f"select {sel} from {src}"
            if "completed_only" in fixes:
                sql += " where status = 'completed'"
            if "dedup" in fixes:
                sql += " qualify row_number() over (partition by order_id order by ordered_at) = 1"
        elif t == "products" and "hist_price" in fixes:
            sql = f"select * replace (round(unit_price / 1.05, 2) as unit_price) from {src}"
        else:
            sql = f"select * from {src}"
        con.execute(f"create table {t} as {sql}")
    con.execute("set enable_external_access = false")
    return con


def marts_connection() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    con.execute("set enable_external_access = false")
    return con


UNSAFE = re.compile(
    r"\b(attach|detach|copy|install|load|pragma|create|insert|update|delete|drop|alter|"
    r"export|import|call|set)\b",
    re.I,
)


def run_model_sql(con: duckdb.DuckDBPyConnection, sql: str) -> list[tuple]:
    """Run untrusted SQL: one read-only statement, no file access, with a timeout."""
    s = str(sql).strip().rstrip(";").strip()
    if ";" in s or not re.match(r"(?is)^(with|select)\b", s) or UNSAFE.search(s):
        raise ValueError("only a single SELECT statement is allowed")
    timer = threading.Timer(TIMEOUT_S, con.interrupt)
    timer.start()
    try:
        return con.execute(s).fetchmany(5)
    finally:
        timer.cancel()


# ---- prompts -----------------------------------------------------------------------


def _describe(con, table: str, notes: dict | None = None) -> str:
    name = table.split(".")[-1]
    lines = [f"TABLE {table}" + (f"  -- {notes[name]}" if notes and name in notes else "")]
    for col, typ, *_ in con.execute(f"describe {table}").fetchall():
        extra = ""
        if typ == "VARCHAR":
            vals = con.execute(
                f"select distinct {col} from {table} where {col} is not null limit 13"
            ).fetchall()
            if len(vals) <= 12:
                extra = "  values: " + ", ".join(sorted(v[0] for v in vals))
        if notes and f"{name}.{col}" in notes:
            extra += "  -- " + notes[f"{name}.{col}"]
        lines.append(f"  {col} {typ}{extra}")
    return "\n".join(lines)


def _glossary(layer: MetricsLayer) -> str:
    out = ["BUSINESS DEFINITIONS"]
    out += [f"- {m['metric'].replace('_', ' ')}: {m['description']}" for m in layer.catalog()]
    out.append("- first order: a customer's first ever order, counting orders of any status")
    return "\n".join(out)


def build_prompt(arm: str) -> str:
    layer = MetricsLayer()
    qs = "\n".join(f"{q['id']}: {q['ask']}" for q in load_questions())
    head = (
        "You are the analytics assistant for Fernwood Goods, an online home-goods retailer. "
        "Data covers 2024-01-01 to 2025-12-31. Answer each question below.\n\n"
    )
    sql_rules = (
        "\n\nFor each question write ONE DuckDB SQL query. The first row of its result "
        "must contain the answer (for 'which' questions: the name and the number). "
        "Reference tables exactly as named above.\n"
        'Return only a JSON array: [{"id": "q01", "sql": "..."}, ...]'
    )
    if arm in ("raw_sql", "raw_sql_glossary"):
        con = raw_connection()
        body = "RAW TABLES\n\n" + "\n\n".join(_describe(con, t) for t in RAW_TABLES)
        if arm == "raw_sql_glossary":
            body += "\n\n" + _glossary(layer)
        return head + body + "\n\nQUESTIONS\n" + qs + sql_rules
    if arm == "marts_sql":
        con = marts_connection()
        body = "WAREHOUSE TABLES\n\n" + "\n\n".join(
            _describe(con, f"marts.{t}", MART_NOTES) for t in MART_TABLES
        )
        return head + body + "\n\n" + _glossary(layer) + "\n\nQUESTIONS\n" + qs + sql_rules
    if arm == "metrics":
        cat = "\n".join(
            f"- {m['metric']}: {m['description']} Slice or filter by: {', '.join(m['dimensions'])}."
            for m in layer.catalog()
        )
        dims = "\n".join(f"- {k}: {v}" for k, v in layer.dimension_descriptions().items())
        fmt = (
            "\n\nYou cannot write SQL. For each question return ONE metrics query, a JSON object "
            "with these keys:\n"
            '  "metrics": [metric names]            required\n'
            '  "group_by": [dimension names]        optional\n'
            '  "grain": day|week|month|quarter|year optional, adds a "period" column\n'
            '  "start", "end": "YYYY-MM-DD"         optional, inclusive\n'
            '  "filters": [{"dimension": d, "op": "="|"!="|"in"|"not in", "value": v}] optional\n'
            '  "order_by": an output column, "-" prefix for descending  optional\n'
            '  "limit": integer                     optional\n'
            "The first row of the result must contain the answer.\n"
            'Return only a JSON array: [{"id": "q01", "query": {...}}, ...]'
        )
        return head + "METRICS\n" + cat + "\n\nDIMENSIONS\n" + dims + "\n\nQUESTIONS\n" + qs + fmt
    raise ValueError(arm)


# ---- scoring -----------------------------------------------------------------------


def _num(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _label_ok(q: dict, row: tuple, gold_label) -> bool:
    if q["label"] == "month":
        for v in row:
            if isinstance(v, dt.date | dt.datetime) and (v.year, v.month) == (
                gold_label.year,
                gold_label.month,
            ):
                return True
            if isinstance(v, str) and (
                gold_label.strftime("%Y-%m") in v or gold_label.strftime("%B").lower() in v.lower()
            ):
                return True
            if isinstance(v, int) and not isinstance(v, bool) and v == gold_label.month:
                return True
        return False
    return any(isinstance(v, str) and v.lower() == str(gold_label).lower() for v in row)


def is_correct(q: dict, rows: list[tuple], gold_row: tuple) -> bool:
    if not rows:
        return False
    row, gold = rows[0], float(gold_row[-1])
    targets = [gold, gold * 100] if q.get("percent") else [gold]
    hit = any(
        abs(n - t) <= REL_TOL * abs(t) for v in row if (n := _num(v)) is not None for t in targets
    )
    if hit and q["kind"] == "label":
        return _label_ok(q, row, gold_row[0])
    return hit


class Scorer:
    def __init__(self) -> None:
        self.layer = MetricsLayer()
        self.marts = marts_connection()
        self.questions = {q["id"]: q for q in load_questions()}
        self.gold = {
            qid: self.marts.execute(q["gold_sql"]).fetchone() for qid, q in self.questions.items()
        }
        self._raw: dict[frozenset, duckdb.DuckDBPyConnection] = {}

    def raw(self, fixes: frozenset = frozenset()) -> duckdb.DuckDBPyConnection:
        if fixes not in self._raw:
            self._raw[fixes] = raw_connection(fixes)
        return self._raw[fixes]

    def score(self, arm: str, answer: dict) -> dict:
        q, gold = self.questions[answer["id"]], self.gold[answer["id"]]
        out = {"id": q["id"], "arm": arm, "gold": gold[-1]}
        try:
            if arm == "metrics":
                _, rows = self.layer.run(Query.from_dict(answer.get("query")), self.marts)
            else:
                con = self.marts if arm == "marts_sql" else self.raw()
                rows = run_model_sql(con, answer.get("sql", ""))
        except MetricsError as e:
            return out | {"outcome": "rejected", "cause": f"request rejected by the layer: {e}"}
        except Exception as e:  # noqa: BLE001  any SQL failure is a loud failure
            return out | {"outcome": "error", "cause": f"SQL error: {str(e).splitlines()[0][:120]}"}
        out["value"] = next(
            (n for v in (rows[0] if rows else ()) if (n := _num(v)) is not None), None
        )
        if is_correct(q, rows, gold):
            return out | {"outcome": "correct", "cause": None}
        return out | {"outcome": "wrong", "cause": self.explain(arm, q, answer, gold)}

    def explain(self, arm: str, q: dict, answer: dict, gold: tuple) -> str:
        """Why was it wrong? Re-run the model's SQL with planted traps removed."""
        if arm == "metrics":
            return "picked the wrong metric, filter or dates"
        if arm == "marts_sql":
            return "wrong logic or definition"
        for size in range(1, len(FIXES) + 1):
            for combo in itertools.combinations(FIXES, size):
                try:
                    rows = run_model_sql(self.raw(frozenset(combo)), answer["sql"])
                except Exception:  # noqa: BLE001
                    continue
                if is_correct(q, rows, gold):
                    return " + ".join(FIXES[f] for f in combo)
        return "wrong logic or definition"


def score_all(responses_dir: Path) -> list[dict]:
    scorer, results = Scorer(), []
    for path in sorted(responses_dir.glob("*/*.json")):
        arm, trial = path.stem.split("__t")
        answers = {a["id"]: a for a in json.loads(path.read_text()) if isinstance(a, dict)}
        for qid in scorer.questions:
            if qid in answers:
                r = scorer.score(arm, answers[qid])
            else:
                r = {
                    "id": qid,
                    "arm": arm,
                    "gold": scorer.gold[qid][-1],
                    "outcome": "error",
                    "cause": "no answer given",
                }
            results.append(r | {"model": path.parent.name, "trial": int(trial)})
    return results


def report(results: list[dict]) -> str:
    lines = ["# Results", ""]
    for model in sorted({r["model"] for r in results}):
        rs = [r for r in results if r["model"] == model]
        trials = len({r["trial"] for r in rs})
        lines += [
            f"## {model}",
            "",
            f"{len(load_questions())} questions x {trials} trials per arm.",
            "",
            "| Arm | Correct | Accuracy | Wrong number, no warning | Failed loudly |",
            "|---|---|---|---|---|",
        ]
        for arm in ARMS:
            a = [r for r in rs if r["arm"] == arm]
            if not a:
                continue
            c = Counter(r["outcome"] for r in a)
            loud = c["error"] + c["rejected"]
            lines.append(
                f"| {arm} | {c['correct']}/{len(a)} | {c['correct'] / len(a):.0%} | "
                f"{c['wrong']} | {loud} |"
            )
        lines += ["", "### Why answers were wrong", "", "| Arm | Cause | Count |", "|---|---|---|"]
        for arm in ARMS:
            causes = Counter(
                r["cause"].split(":")[0]
                for r in rs
                if r["arm"] == arm and r["outcome"] != "correct"
            )
            for cause, n in causes.most_common():
                lines.append(f"| {arm} | {cause} | {n} |")
        lines += [
            "",
            "### Correct answers per question (out of trials)",
            "",
            "| Question | " + " | ".join(ARMS) + " |",
            "|---|" + "---|" * len(ARMS),
        ]
        per = defaultdict(Counter)
        for r in rs:
            per[r["id"]][r["arm"]] += r["outcome"] == "correct"
        for q in load_questions():
            lines.append(
                f"| {q['id']} {q['ask']} | "
                + " | ".join(str(per[q["id"]][arm]) for arm in ARMS)
                + " |"
            )
        lines.append("")
    return "\n".join(lines)


# ---- live run (needs an API key) ---------------------------------------------------


def run_live(model: str, trials: int) -> None:
    import anthropic  # uv run --with anthropic ...

    client = anthropic.Anthropic()
    out_dir = HERE / "responses" / model
    out_dir.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        prompt = build_prompt(arm)
        for t in range(1, trials + 1):
            msg = client.messages.create(
                model=model, max_tokens=8000, messages=[{"role": "user", "content": prompt}]
            )
            text = msg.content[0].text
            payload = text[text.index("[") : text.rindex("]") + 1]
            json.loads(payload)  # fail loudly on malformed output
            (out_dir / f"{arm}__t{t}.json").write_text(payload)
            print(f"saved {arm} trial {t}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prompts")
    sub.add_parser("score")
    live = sub.add_parser("run")
    live.add_argument("--model", required=True)
    live.add_argument("--trials", type=int, default=5)
    args = ap.parse_args()
    if args.cmd == "prompts":
        (HERE / "prompts").mkdir(exist_ok=True)
        for arm in ARMS:
            (HERE / "prompts" / f"{arm}.md").write_text(build_prompt(arm) + "\n")
            print(f"wrote prompts/{arm}.md")
    elif args.cmd == "score":
        results = score_all(HERE / "responses")
        (HERE / "results").mkdir(exist_ok=True)
        (HERE / "results" / "results.json").write_text(json.dumps(results, indent=1, default=str))
        text = report(results)
        (HERE / "results" / "RESULTS.md").write_text(text + "\n")
        print(text)
    else:
        run_live(args.model, args.trials)


if __name__ == "__main__":
    main()
