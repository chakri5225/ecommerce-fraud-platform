{{ config(materialized='incremental', unique_key='return_id', incremental_strategy='merge') }}

-- Every return with the fraud rules it breaks. A return comes back through here when its
-- status changes, because the parcel's weight is only known once the warehouse has it.
with history as (
    select * from {{ ref('int_return_history') }}
    {{ new_rows_only('loaded_at') }}
),

rules as (
    select
        *,
        coalesce(weight_ratio < {{ var('empty_box_weight_ratio') }}, false) as is_empty_box,
        reason_code = 'not_received'
            and earlier_not_received_claims >= {{ var('repeat_not_received_claims') }} as is_repeat_not_received,
        people_on_device >= {{ var('people_per_device') }} as is_shared_device,
        coalesce(
            earlier_returns >= {{ var('min_earlier_returns') }}
            and earlier_return_rate >= {{ var('high_return_rate') }}, false
        ) as is_high_return_rate
    from history
)

select
    return_id,
    order_id,
    order_item_id,
    person_id,
    seller_id,
    device_id,
    category,
    reason_code,
    reason_text,
    return_status,
    refund_amount,
    weight_ratio,
    earlier_returns,
    earlier_not_received_claims,
    earlier_return_rate,
    people_on_device,
    is_empty_box,
    is_repeat_not_received,
    is_shared_device,
    is_high_return_rate,
    is_empty_box or is_repeat_not_received or is_shared_device or is_high_return_rate as is_flagged,
    case
        when is_empty_box then 'empty_box'
        when is_shared_device then 'shared_device'
        when is_repeat_not_received then 'repeat_not_received'
        when is_high_return_rate then 'high_return_rate'
    end as main_reason,
    requested_at,
    updated_at,
    loaded_at
from rules
