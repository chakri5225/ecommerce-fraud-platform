-- One row per day, for the dashboard
with orders as (
    select
        cast(ordered_at as date) as day,
        count(distinct order_id) as orders,
        sum(amount) as sales,
        count(distinct case when is_flagged then order_id end) as flagged_orders,
        sum(case when is_flagged then amount else 0 end) as flagged_sales
    from {{ ref('fct_order_risk') }}
    group by cast(ordered_at as date)
),

returns as (
    select
        cast(requested_at as date) as day,
        count(*) as returns,
        sum(refund_amount) as refund_amount,
        sum(case when is_flagged then 1 else 0 end) as flagged_returns,
        sum(case when is_flagged then refund_amount else 0 end) as flagged_refund_amount
    from {{ ref('fct_return_risk') }}
    group by cast(requested_at as date)
)

select
    coalesce(o.day, r.day) as day,
    coalesce(o.orders, 0) as orders,
    coalesce(o.sales, 0) as sales,
    coalesce(o.flagged_orders, 0) as flagged_orders,
    coalesce(o.flagged_sales, 0) as flagged_sales,
    coalesce(r.returns, 0) as returns,
    coalesce(r.refund_amount, 0) as refund_amount,
    coalesce(r.flagged_returns, 0) as flagged_returns,
    coalesce(r.flagged_refund_amount, 0) as flagged_refund_amount
from orders as o
full outer join returns as r on o.day = r.day
