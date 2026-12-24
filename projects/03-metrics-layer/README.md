# 03 Metrics Layer

Every business number is defined once, in `metrics.yml`. You ask for a metric by name and the
layer writes the SQL. Nobody types a join, a status filter or a revenue formula again, so nobody
gets them wrong.

```bash
uv run python projects/03-metrics-layer/metrics_layer.py --list
uv run python projects/03-metrics-layer/metrics_layer.py \
  --query '{"metrics": ["net_revenue", "average_order_value"], "group_by": ["region"], "start": "2025-01-01", "end": "2025-12-31"}'
```

## What is in it

- 18 metrics on 5 models (orders, order lines, marketing, subscriptions, tickets): 13 plain
  measures and 5 ratios (average order value, cancel rate, refund rate, gross margin %,
  customer acquisition cost).
- A request is a small JSON object: metrics, group_by, grain, start, end, filters, order_by,
  limit. That is the whole language.
- A compiler (`metrics_layer.py`, under 300 lines) that turns a request into one SQL statement.

## Result

16 tests pass. They prove three things:

1. **Same answer as hand-written SQL** for revenue, ratios, joined dimensions, and metrics from
   two different tables lined up by month.
2. **Recovers the planted truth:** acquisition cost by channel comes out within 5% of the $40,
   $65 and $15 planted in project 01.
3. **Fails loudly:** an unknown metric, a dimension the metric does not support, a bad date, an
   extra key or an oversized limit is rejected with a message listing what is allowed. A filter
   value containing SQL is treated as plain text and matches nothing.

## Limits

No snapshot metrics (for example "active subscribers on a date"), no period-over-period
functions, one time column per model. Those are the next things a real layer needs.
