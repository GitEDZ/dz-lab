select
    subscription_id,
    customer_id,
    plan,
    cast(started_on as date) as started_on,
    cast(ended_on as date) as ended_on,
    monthly_fee
from {{ source('raw', 'subscriptions') }}
