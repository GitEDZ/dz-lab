select
    order_id,
    line_number,
    product_id,
    quantity,
    unit_price,
    round(quantity * unit_price, 2) as line_amount
from {{ source('raw', 'order_items') }}
