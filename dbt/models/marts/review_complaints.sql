-- Every 1 or 2 star review with a comment that the AI has read, and whether the order had arrived
select
    r.review_id,
    r.order_id,
    r.review_score,
    r.review_text,
    l.reason as ai_reason,
    l.pushes_for_refund,
    coalesce(o.delivered_at < r.created_at + interval '1 day', false) as was_delivered,
    coalesce(o.delivered_at > o.estimated_delivery_at + interval '1 day', false) as was_late,
    r.created_at
from {{ ref('stg_order_reviews') }} as r
inner join {{ source('llm', 'message_labels') }} as l on r.review_text = l.message_text
inner join {{ ref('stg_orders') }} as o on r.order_id = o.order_id
where r.review_score <= 2
