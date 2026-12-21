-- net_revenue must never include shipping or come from non-completed orders.
select order_id
from {{ ref('fct_orders') }}
where (not is_completed and net_revenue <> 0)
   or (is_completed and abs(net_revenue - (order_total - shipping_fee)) > 0.01)
