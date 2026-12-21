-- Spend and signups per channel per day. Organic channels have signups and zero spend.
with signups as (
    select signup_date as day, acquisition_channel as channel, count(*) as signups
    from {{ ref('stg_customers') }}
    group by 1, 2
),

spend as (
    select spend_date as day, channel, spend from {{ ref('stg_marketing_spend') }}
)

select
    coalesce(s.day, g.day) as day,
    coalesce(s.channel, g.channel) as channel,
    coalesce(s.spend, 0) as spend,
    coalesce(g.signups, 0) as signups
from spend s
full outer join signups g on s.day = g.day and s.channel = g.channel
