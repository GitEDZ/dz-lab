# 02 Warehouse

A dbt project that turns Fernwood's raw exports into a tested star schema. It runs on DuckDB
locally, and the same models run on Snowflake by switching the target.

```
raw parquet ──> staging (8 views: clean, rename, dedupe) ──> marts (7 tables)
                                                               fct_orders
                                                               fct_order_lines
                                                               fct_subscriptions
                                                               fct_marketing_daily
                                                               fct_support_tickets
                                                               dim_customers
                                                               dim_products
```

## The one definition everything depends on

**Net revenue = subtotal minus discount, completed orders only, shipping excluded.** It is
computed once, in `fct_orders.net_revenue`, and enforced by a test
(`assert_no_shipping_in_revenue`). Every later project uses this column instead of
re-deriving revenue.

## What the warehouse protects you from

Measured on this data. Each row is a plausible query someone would write against the raw files:

| Mistake | Effect |
|---|---|
| Revenue = sum of `order_total` (2025) | $25.50M instead of $24.18M, **5.5% too high** (includes shipping, cancelled and refunded orders) |
| Item sales = quantity x product price (2024) | $9.73M instead of $9.26M, **5.0% too high** (products table has today's price) |
| Orders = count of raw rows (2025) | 120,477 instead of 119,991 (export repeats rows) |

## Run

```bash
export DZ_LAB_ROOT=$PWD             # at repo root; PowerShell: $env:DZ_LAB_ROOT = (Get-Location)
cd projects/02-warehouse
uv run dbt build --profiles-dir .   # builds models and runs every test
uv run dbt docs generate --profiles-dir . && uv run dbt docs serve --profiles-dir .
```

Snowflake: `uv add dbt-snowflake`, set the `SNOWFLAKE_*` variables in `profiles.yml`, upload the
parquet files to a stage, then `dbt build --target snowflake`. [UNRUN: needs a Snowflake trial
account.]

## Result

`dbt build`: PASS=45 WARN=0 ERROR=0 (8 views, 7 tables, 30 tests) in a few seconds.
