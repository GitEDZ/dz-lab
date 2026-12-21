select
    subscription_id,
    customer_id,
    plan,
    started_on,
    ended_on,
    ended_on is null as is_active,
    datediff('day', started_on, coalesce(ended_on, date '2025-12-31')) as tenure_days,
    monthly_fee
from {{ ref('stg_subscriptions') }}
