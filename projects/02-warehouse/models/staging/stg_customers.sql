select
    customer_id,
    cast(signup_date as date) as signup_date,
    region,
    acquisition_channel
from {{ source('raw', 'customers') }}
