-- The raw export repeats some rows. Keep exactly one row per order_id.
with ranked as (
    select
        *,
        row_number() over (partition by order_id order by ordered_at) as rn
    from {{ source('raw', 'orders') }}
)

select
    order_id,
    customer_id,
    ordered_at,
    cast(ordered_at as date) as order_date,
    status,
    discount_code,
    subtotal,
    discount_amount,
    shipping_fee,
    order_total
from ranked
where rn = 1
