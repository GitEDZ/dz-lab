-- One row per order line. Uses the price paid on the line, never the current list price.
select
    i.order_id,
    i.line_number,
    o.customer_id,
    o.order_date,
    o.status,
    i.product_id,
    p.category,
    i.quantity,
    i.unit_price as price_paid,
    i.line_amount,
    round(i.quantity * p.unit_cost, 2) as line_cogs
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o using (order_id)
join {{ ref('stg_products') }} p using (product_id)
