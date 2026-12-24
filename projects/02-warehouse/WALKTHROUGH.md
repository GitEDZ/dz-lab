# Walkthrough: how the warehouse works, start to finish

## 1. The problem it solves

Project 01 produced raw files that look like a real company's exports: duplicated rows, a
products table that only knows today's price, and an orders table where "total" includes
shipping and cancelled orders. Five analysts querying those files directly would get five
different revenue numbers. A warehouse fixes this once, in code, with tests, so everyone gets
the same number.

## 2. What dbt is

dbt is a tool that runs SQL `select` statements in the right order and saves each result as a
view or table. You write one `.sql` file per model. dbt figures out the order from `ref()`
calls, runs everything, and then runs your tests. That is all it is: SQL files, dependency
order, tests, and docs.

## 3. Read the files in this order

1. **`dbt_project.yml`** names the project and sets defaults: everything in `staging/` becomes a
   view, everything in `marts/` becomes a table. Views are cheap and always fresh; tables are
   faster to read and worth it for things queried a lot.
2. **`profiles.yml`** is the connection. `dev` points at a DuckDB file; `snowflake` points at a
   real warehouse. The models never mention a database. That is why the same project runs in
   both places: you change the target, not the SQL.
3. **`models/staging/_sources.yml`** declares the raw files. `source('raw', 'orders')` in SQL
   becomes "read `data/raw/orders.parquet`". Declaring sources means dbt knows where data enters
   and can draw lineage from it.
4. **`models/staging/*.sql`** has one model per raw table, doing only light work: cast types,
   rename columns, and in `stg_orders`, remove duplicate rows with
   `row_number() over (partition by order_id)` and keep row 1. No business logic here.
5. **`models/marts/*.sql`** is where business logic lives, once. `fct_orders` defines
   `net_revenue`. `fct_order_lines` uses the price paid on the line, not the product's current
   price. `dim_customers` rolls up each customer's orders and Plus status.

## 4. Facts and dimensions

- A **fact** table holds events you count or sum: orders, order lines, subscriptions, daily
  spend. Each has a clear grain, meaning what one row is. `fct_orders` is one row per order;
  `fct_order_lines` is one row per order line. Mixing grains is how numbers get double counted.
- A **dimension** describes things: customers, products. You join facts to dimensions to slice
  by region, category or channel.

This layout is a star schema: facts in the middle, dimensions around them.

## 5. `ref()` is the important part

Every model reads other models with `{{ ref('stg_orders') }}`, never by a hard-coded table name.
That single habit gives you three things: dbt knows the dependency graph and runs things in
order, it writes the right schema name for whichever target you are on, and the docs can draw
lineage from raw file to final table.

## 6. Tests

Two kinds run on every `dbt build`:

- **Generic tests** in the `.yml` files: `unique`, `not_null`, `relationships` (every order's
  customer exists), `accepted_values` (status is one of three values), and one written here,
  `dbt_utils_free_unique_combo`, which checks that a grain like (order_id, line_number) has no
  repeats.
- **Singular tests** in `tests/`: a query that returns the rows that break a rule. Zero rows
  means pass. One checks that order lines add up to the order subtotal; the other checks that
  revenue never includes shipping or non-completed orders.

If a test fails, the build fails. A broken definition never reaches a dashboard.

## 7. What it proves, in numbers

Querying the raw files the obvious way overstates 2025 revenue by 5.5% and 2024 item sales by 5.0%,
and overcounts orders. The warehouse makes those mistakes impossible for anyone who uses it.

## 8. What you would say in an interview, in 30 seconds

"I modeled the raw exports into a tested star schema in dbt: staging views that clean and
dedupe, marts that hold the business logic once. Revenue is defined in one column with a test
that enforces the definition. It runs on DuckDB locally and on Snowflake by switching the
target. I can show the specific mistakes it prevents and what each would have cost."
