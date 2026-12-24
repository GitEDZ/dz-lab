-- One row per support ticket.
select
    t.ticket_id,
    t.customer_id,
    t.order_id,
    t.opened_date,
    t.ticket_type
from {{ ref('stg_support_tickets') }} t
