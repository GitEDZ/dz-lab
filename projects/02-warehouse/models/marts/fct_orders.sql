-- One row per order. The revenue rules live here, once, so nobody re-derives them:
--   net_revenue = subtotal - discount, completed orders only. Excludes shipping.
with lines as (
    select
        o.order_id,
        sum(i.quantity) as units,
        sum(round(i.quantity * p.unit_cost, 2)) as cogs
    from {{ ref('stg_order_items') }} i
    join {{ ref('stg_products') }} p using (product_id)
    join {{ ref('stg_orders') }} o using (order_id)
    group by 1
)

select
    o.order_id,
    o.customer_id,
    o.order_date,
    o.ordered_at,
    o.status,
    o.status = 'completed' as is_completed,
    o.discount_code,
    o.subtotal,
    o.discount_amount,
    o.shipping_fee,
    o.order_total,
    case when o.status = 'completed' then o.subtotal - o.discount_amount else 0 end as net_revenue,
    case when o.status = 'completed' then l.cogs else 0 end as cogs,
    l.units,
    row_number() over (partition by o.customer_id order by o.ordered_at) = 1 as is_first_order
from {{ ref('stg_orders') }} o
join lines l using (order_id)
