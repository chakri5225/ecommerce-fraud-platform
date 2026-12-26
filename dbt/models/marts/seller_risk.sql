-- One row per seller with at least one order
with orders as (
    select
        seller_id,
        count(*) as orders,
        count(distinct person_id) as buyers,
        sum(amount) as sales,
        sum(case when is_flagged then 1 else 0 end) as flagged_orders,
        sum(case when is_flagged then amount else 0 end) as flagged_sales
    from {{ ref('fct_order_risk') }}
    group by seller_id
),

reviews as (
    select
        s.seller_id,
        count(*) as reviews,
        avg(case when r.review_score = 5 then 1.0 else 0.0 end) as five_star_share
    from {{ ref('stg_order_reviews') }} as r
    inner join {{ ref('fct_order_risk') }} as s on r.order_id = s.order_id
    group by s.seller_id
)

select
    o.seller_id,
    s.city,
    s.state,
    o.orders,
    o.buyers,
    o.sales,
    o.flagged_orders,
    o.flagged_orders / o.orders as flagged_share,
    o.flagged_sales,
    coalesce(r.reviews, 0) as reviews,
    r.five_star_share,
    case
        when o.flagged_orders >= 5 and o.flagged_orders / o.orders >= 0.2 then 'high'
        when o.flagged_orders >= 2 then 'medium'
        else 'low'
    end as risk_level
from orders as o
inner join {{ ref('stg_sellers') }} as s on o.seller_id = s.seller_id
left join reviews as r on o.seller_id = r.seller_id
