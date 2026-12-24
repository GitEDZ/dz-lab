# Walkthrough: how the metrics layer works, start to finish

## 1. The problem it solves

The warehouse in project 02 has clean tables, but a person or an AI still has to write SQL
against them, and still has to remember that revenue means completed orders only. A metrics
layer removes that step. The definition lives in one file. Everyone, human or AI, asks for
`net_revenue` by name.

## 2. The two ideas in `metrics.yml`

- A **model** is a mart table, its date column, the tables it can join to, and the list of
  dimensions you may slice by. `region` on the orders model is defined as `customers.region`,
  so the layer knows a join is needed.
- A **metric** is a name, a formula and a description. `net_revenue` is `sum(base.net_revenue)`
  on the orders model. A **ratio** metric names a numerator and a denominator, each of which is
  another metric.

## 3. What happens when you ask a question

Take: net revenue and acquisition cost by month for 2025.

1. **Validate.** Every key in the request must be a known key. Dates must be real dates. The
   grain must be one of day, week, month, quarter, year.
2. **Expand ratios.** Acquisition cost becomes its two parts: marketing spend and new customers.
3. **Group by model.** Net revenue comes from orders; spend and new customers come from
   marketing. Each model gets its own sub-query (a CTE), aggregated to the same grain.
4. **Check dimensions.** Every group-by and filter must exist on every model involved. Asking
   for revenue by product category fails, because an order can hold several categories. The
   error says which dimensions are allowed.
5. **Add only the joins that are needed.** The customers table is joined only if a requested
   dimension uses it.
6. **Join the sub-queries on the shared keys** (here, the month), then compute ratios at the
   end as numerator divided by denominator.

## 4. Why ratios are computed last

Average order value by region is total revenue divided by total orders in that region. If you
averaged a pre-computed ratio across rows you would get the average of averages, which is
wrong whenever groups differ in size. So the layer always sums the parts first and divides once.

## 5. Why metrics from different tables are aggregated separately

Joining orders to daily marketing rows directly would repeat each order once per marketing
row and inflate revenue. This is called fan-out. The layer aggregates each table to the
requested grain first, then joins the small results. Nothing can be double counted.

## 6. Safety

A request never contains SQL. Filter values are rendered as quoted literals, so text like
`West' or 1=1 --` is just a region name that matches nothing. That matters in project 04 and
09, where the request is written by an AI.

## 7. What you would say in an interview, in 30 seconds

"I built a small semantic layer: metric definitions in YAML and a compiler that turns a
request for metrics, dimensions and dates into SQL. It aggregates each fact table separately to
avoid fan-out, computes ratios after aggregation, and rejects anything it does not recognise.
Tests show it matches hand-written SQL and recovers known values planted in the data."
