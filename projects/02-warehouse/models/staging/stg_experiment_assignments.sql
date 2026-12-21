select
    customer_id,
    experiment,
    variant,
    cast(assigned_date as date) as assigned_date
from {{ source('raw', 'experiment_assignments') }}
