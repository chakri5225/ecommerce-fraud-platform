-- Runs once, when the database volume is first created.
--   shop: the marketplace's own database. This is what the pipeline ingests.
--   lab:  the answer key (what is simulated, and what is fraud). Never ingested,
--         only used to measure how many fraud cases the dbt models catch.

CREATE SCHEMA shop;
CREATE SCHEMA lab;

-- ---------------------------------------------------------------------------
-- Tables from the real Olist dataset. Column names are Olist's, typos included.
-- ---------------------------------------------------------------------------
CREATE TABLE shop.category_translation (
    product_category_name         text PRIMARY KEY,
    product_category_name_english text NOT NULL
);

CREATE TABLE shop.sellers (
    seller_id              text PRIMARY KEY,
    seller_zip_code_prefix text NOT NULL,      -- text, because codes can start with 0
    seller_city            text NOT NULL,
    seller_state           text NOT NULL
);

CREATE TABLE shop.products (
    product_id                 text PRIMARY KEY,
    product_category_name      text,           -- missing for some real products
    product_name_lenght        integer,
    product_description_lenght integer,
    product_photos_qty         integer,
    product_weight_g           integer,
    product_length_cm          integer,
    product_height_cm          integer,
    product_width_cm           integer
);

-- Olist creates a new customer_id for every order.
-- customer_unique_id is the actual person.
CREATE TABLE shop.customers (
    customer_id              text PRIMARY KEY,
    customer_unique_id       text NOT NULL,
    customer_zip_code_prefix text NOT NULL,
    customer_city            text NOT NULL,
    customer_state           text NOT NULL
);

CREATE TABLE shop.orders (
    order_id                      text PRIMARY KEY,
    customer_id                   text NOT NULL REFERENCES shop.customers,
    order_status                  text NOT NULL,
    order_purchase_timestamp      timestamp NOT NULL,
    order_approved_at             timestamp,
    order_delivered_carrier_date  timestamp,
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp,
    updated_at                    timestamp NOT NULL   -- added: when the row last changed
);

CREATE TABLE shop.order_items (
    order_id            text NOT NULL REFERENCES shop.orders,
    order_item_id       integer NOT NULL,      -- 1, 2, 3... within the order
    product_id          text NOT NULL REFERENCES shop.products,
    seller_id           text NOT NULL REFERENCES shop.sellers,
    shipping_limit_date timestamp NOT NULL,
    price               numeric(10,2) NOT NULL,
    freight_value       numeric(10,2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE shop.order_payments (
    order_id             text NOT NULL REFERENCES shop.orders,
    payment_sequential   integer NOT NULL,
    payment_type         text NOT NULL,
    payment_installments integer NOT NULL,
    payment_value        numeric(10,2) NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE shop.order_reviews (
    review_id               text NOT NULL,     -- not unique on its own in the real data
    order_id                text NOT NULL REFERENCES shop.orders,
    review_score            integer NOT NULL,
    review_comment_title    text,
    review_comment_message  text,              -- real customer comments, in Portuguese
    review_creation_date    timestamp NOT NULL,
    review_answer_timestamp timestamp NOT NULL,
    PRIMARY KEY (review_id, order_id)
);

-- ---------------------------------------------------------------------------
-- Tables Olist does not publish. Everything in them is simulated.
-- ---------------------------------------------------------------------------
CREATE TABLE shop.seller_logins (
    seller_id  text PRIMARY KEY REFERENCES shop.sellers,
    device_id  text NOT NULL,
    ip_address inet NOT NULL
);

CREATE TABLE shop.checkout_sessions (
    order_id         text PRIMARY KEY REFERENCES shop.orders,
    device_id        text NOT NULL,
    ip_address       inet NOT NULL,
    card_fingerprint text                      -- same card, same value; empty if not paid by credit card
);

CREATE TABLE shop.returns (
    return_id             text PRIMARY KEY,
    order_id              text NOT NULL,
    order_item_id         integer NOT NULL,
    reason_code           text NOT NULL,       -- what the customer picked in the dropdown
    reason_text           text NOT NULL,       -- what they typed, in Portuguese; the LLM reads it in step 6
    return_status         text NOT NULL CHECK (return_status IN ('requested', 'received', 'refunded')),
    refund_amount         numeric(10,2) NOT NULL,
    received_weight_g     integer,             -- warehouse scale; empty for "never arrived" claims
    requested_at          timestamp NOT NULL,
    received_at           timestamp,
    refunded_at           timestamp,
    updated_at            timestamp NOT NULL,
    UNIQUE (order_id, order_item_id),
    FOREIGN KEY (order_id, order_item_id) REFERENCES shop.order_items
);

CREATE INDEX ON shop.customers (customer_unique_id);
CREATE INDEX ON shop.orders (customer_id);
CREATE INDEX ON shop.order_items (seller_id);
CREATE INDEX ON shop.order_items (product_id);
CREATE INDEX ON shop.order_reviews (order_id);

-- ---------------------------------------------------------------------------
-- Answer key
-- ---------------------------------------------------------------------------
CREATE TABLE lab.simulated_orders (            -- every order that is NOT from Olist
    order_id  text PRIMARY KEY REFERENCES shop.orders,
    behaviour text NOT NULL,
    group_id  text                             -- the ring or fake seller behind the order
);
CREATE TABLE lab.fraud_orders (
    order_id text PRIMARY KEY REFERENCES shop.orders,
    pattern  text NOT NULL
);
CREATE TABLE lab.fraud_returns (
    return_id text PRIMARY KEY REFERENCES shop.returns,
    pattern   text NOT NULL
);
CREATE TABLE lab.simulation (
    only_row    boolean PRIMARY KEY DEFAULT true CHECK (only_row),
    random_seed integer NOT NULL,
    last_day    date NOT NULL                  -- the shop's own calendar
);

-- The list of tables the CDC tool may read in step 2. lab is left out on purpose.
CREATE PUBLICATION shop_publication FOR TABLES IN SCHEMA shop;
