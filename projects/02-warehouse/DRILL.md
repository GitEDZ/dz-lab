# Drill: 02 Warehouse

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. What does `ref()` do that a hard-coded table name does not?
   <details><summary>Answer</summary>It builds the dependency graph so dbt runs models in order, resolves the right schema for the current target, and gives lineage for docs. Hard-coding breaks all three.</details>

2. View vs table vs incremental vs ephemeral: when is each right?
   <details><summary>Answer</summary>View: light transforms, always fresh, cheap to build (staging). Table: heavy queries read often (marts). Incremental: large facts where you only add or merge new rows each run. Ephemeral: reusable logic inlined as a CTE, no object created.</details>

3. Why is `profiles.yml` separate from the models?
   <details><summary>Answer</summary>Connections and credentials differ by environment and person; models should not. The same SQL runs on DuckDB or Snowflake by changing the target.</details>

4. What is the grain of `fct_orders` and `fct_order_lines`, and why does it matter?
   <details><summary>Answer</summary>One row per order; one row per order line. Joining order-level amounts to line-level rows repeats them and double counts.</details>

5. How does `stg_orders` remove duplicates, and why there rather than in a mart?
   <details><summary>Answer</summary>`row_number()` partitioned by order_id, keep row 1. Staging is where raw data is made trustworthy, so every downstream model inherits the fix.</details>

6. Define net revenue here and name the test that enforces it.
   <details><summary>Answer</summary>Subtotal minus discount, completed orders only, shipping excluded. `assert_no_shipping_in_revenue`.</details>

7. Why compute revenue from the order line price and not the product table?
   <details><summary>Answer</summary>The product table holds today's price, 5% above 2024 prices. The line price is what the customer actually paid.</details>

8. Generic test vs singular test?
   <details><summary>Answer</summary>Generic: reusable and parameterized, applied in YAML (unique, not_null, relationships). Singular: a one-off SQL query returning violating rows; zero rows is a pass.</details>

9. What does `dbt build` do that `dbt run` does not?
   <details><summary>Answer</summary>It runs models, tests, seeds and snapshots together in dependency order, and skips downstream models when an upstream test fails.</details>

10. What changes to run this on Snowflake?
    <details><summary>Answer</summary>Install the Snowflake adapter, fill in the snowflake target's account, user, role, warehouse and database, load the raw files to a stage or tables, and run with `--target snowflake`. No model SQL changes, except the external parquet source, which would point at the stage.</details>
