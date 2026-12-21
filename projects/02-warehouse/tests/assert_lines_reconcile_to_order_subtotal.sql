-- Every order's line amounts must add up to its subtotal (within a cent of rounding per line).
select o.order_id, o.subtotal, sum(l.line_amount) as line_total
from {{ ref('fct_orders') }} o
join {{ ref('fct_order_lines') }} l using (order_id)
group by 1, 2
having abs(o.subtotal - sum(l.line_amount)) > 0.01 * count(*)
