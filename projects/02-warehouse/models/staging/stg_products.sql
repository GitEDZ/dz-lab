-- unit_price is TODAY's list price. Historical revenue must use order_items.unit_price.
select
    product_id,
    product_name,
    category,
    unit_price as current_list_price,
    unit_cost
from {{ source('raw', 'products') }}
