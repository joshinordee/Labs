-- Milestone 1: Schema design and integrity
--
-- This is a deliberately weak first draft written in a hurry. It stores the
-- right facts but lets the database accept almost anything. Your job is to make
-- the database itself refuse bad data. Read docs/milestone-1.md for the rules.
--
-- Run `make test-m1` to see which rules are still missing.

CREATE TABLE customers (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      TEXT,
    name       TEXT,
    created_at TIMESTAMPTZ
);

CREATE TABLE products (
    id       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku      TEXT,
    name     TEXT,
    category TEXT,
    price    REAL,
    stock    INTEGER
);

CREATE TABLE orders (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id BIGINT,
    status      TEXT,
    created_at  TIMESTAMPTZ
);

CREATE TABLE order_items (
    order_id   BIGINT,
    product_id BIGINT,
    quantity   INTEGER,
    unit_price REAL
);
