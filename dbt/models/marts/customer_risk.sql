-- One row per person who has returned something
with items as (
    select person_id, count(distinct order_id) as orders, count(*) as items, sum(price) as spent
    from {{ ref('int_order_items') }}
    group by person_id
),

returns as (
    select
        person_id,
        count(*) as returned_items,
        sum(refund_amount) as refund_amount,
        sum(case when is_flagged then 1 else 0 end) as flagged_returns,
        sum(case when is_flagged then refund_amount else 0 end) as flagged_refund_amount,
        max(people_on_device) as people_on_device,
        max(requested_at) as last_return_at
    from {{ ref('fct_return_risk') }}
    group by person_id
)

select
    r.person_id,
    i.orders,
    i.items,
    i.spent,
    r.returned_items,
    r.returned_items / i.items as return_rate,
    r.refund_amount,
    r.flagged_returns,
    r.flagged_refund_amount,
    r.people_on_device,
    case
        when r.flagged_returns >= 2 then 'high'
        when r.flagged_returns = 1 then 'medium'
        else 'low'
    end as risk_level,
    r.last_return_at
from returns as r
inner join items as i on r.person_id = i.person_id
