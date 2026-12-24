# Drill: 03 Metrics Layer

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. What is a metrics layer (semantic layer) in one sentence?
   <details><summary>Answer</summary>A place where each business metric is defined once as code, so every tool and person gets the same number by asking for the metric by name.</details>

2. Dimension vs measure vs metric?
   <details><summary>Answer</summary>A dimension is something you slice by (region). A measure is an aggregation on one table (sum of revenue). A metric is a named business number, either a measure or a formula over measures (a ratio).</details>

3. Why must a ratio be computed after aggregation?
   <details><summary>Answer</summary>Dividing sums gives the true ratio for the group. Averaging row-level or sub-group ratios weights small groups the same as large ones and gives the wrong number.</details>

4. What is fan-out and how does this layer avoid it?
   <details><summary>Answer</summary>Joining two fact tables at different grains repeats rows and inflates sums. The layer aggregates each model in its own CTE to the requested keys, then joins the aggregated results.</details>

5. Why can I not get net revenue by product category?
   <details><summary>Answer</summary>Net revenue is defined at order grain (after order-level discounts), and one order can contain several categories. The orders model has no category dimension, so the layer refuses. Item sales, at line grain, can be split by category.</details>

6. Which metric here is not additive, and what goes wrong if you sum it?
   <details><summary>Answer</summary>Active buyers is a distinct count. Summing monthly values counts a customer once per month they bought, overstating the yearly number.</details>

7. How does the layer decide whether to join the customers table?
   <details><summary>Answer</summary>Each dimension has an expression such as customers.region. A join is added only if a requested group-by or filter expression references that alias.</details>

8. How is SQL injection prevented?
   <details><summary>Answer</summary>Requests carry names and values, never SQL. Names must exist in the YAML. Values are rendered as quoted literals with quotes doubled, and operators come from a fixed list.</details>

9. What happens on an unknown metric, and why is that the right behaviour?
   <details><summary>Answer</summary>It raises an error listing the available metrics. A loud failure is better than a guessed number, especially when the caller is an AI.</details>

10. Name two things this layer cannot do that a production one must.
    <details><summary>Answer</summary>Snapshot or semi-additive metrics (balances, active subscribers on a date) and time comparisons (year over year). Also access control and caching.</details>
