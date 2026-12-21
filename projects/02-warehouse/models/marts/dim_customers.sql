with orders as (
    select
        customer_id,
        min(order_date) as first_order_date,
        max(order_date) as last_order_date,
        count(*) filter (where is_completed) as completed_orders,
        sum(net_revenue) as lifetime_net_revenue
    from {{ ref('fct_orders') }}
    group by 1
),

plus as (
    select customer_id, bool_or(ended_on is null) as is_plus_now, min(started_on) as first_plus_date
    from {{ ref('stg_subscriptions') }}
    group by 1
)

select
    c.customer_id,
    c.signup_date,
    c.region,
    c.acquisition_channel,
    o.first_order_date,
    o.last_order_date,
    coalesce(o.completed_orders, 0) as completed_orders,
    coalesce(o.lifetime_net_revenue, 0) as lifetime_net_revenue,
    coalesce(p.is_plus_now, false) as is_plus_now,
    p.first_plus_date,
    e.variant as free_ship_2025_variant
from {{ ref('stg_customers') }} c
left join orders o using (customer_id)
left join plus p using (customer_id)
left join {{ ref('stg_experiment_assignments') }} e
    on e.customer_id = c.customer_id and e.experiment = 'free_ship_2025'
