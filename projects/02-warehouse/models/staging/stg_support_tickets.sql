select
    ticket_id,
    customer_id,
    order_id,
    opened_at,
    cast(opened_at as date) as opened_date,
    ticket_type
from {{ source('raw', 'support_tickets') }}
