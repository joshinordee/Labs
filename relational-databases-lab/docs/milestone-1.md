# Milestone 1: Schema design and integrity

## Scenario

ShopLedger's first schema was written in a hurry. It stores the right facts, but the database accepts almost anything: negative prices, orders for customers who don't exist, two customers with the same email, money stored as floating point. Bugs in the application are already corrupting data.

## Objective

Rewrite `db/migrations/001_schema.sql` so Postgres itself enforces the business rules below, regardless of what the application does.

## Files

- Edit: `db/migrations/001_schema.sql`
- Read: `tests/test_m1_schema.py` (the acceptance tests) and `tests/conftest.py` (how the test database is built)

## Business rules

**Customers**
- Email and name are required. Emails are unique.
- `created_at` is set automatically when a row is inserted.

**Products**
- SKU, name, category, price and stock are required. SKUs are unique.
- Price is never negative. Stock is never negative.
- Money must be exact (no rounding error).

**Orders**
- Every order belongs to an existing customer, and a customer who has orders cannot be deleted.
- Status is one of `pending`, `paid`, `shipped`, `cancelled`. A new order is `pending` unless stated otherwise.
- `created_at` is set automatically.

**Order items**
- Each item belongs to an existing order and refers to an existing product.
- Quantity is greater than zero. `unit_price` is the price at the time of purchase (exact, never negative).
- A product can appear only once per order.
- Deleting an order deletes its items. A product that has been sold cannot be deleted.

You choose the column types, key design and constraint details. The tests check behavior, not how you write it.

## Acceptance criteria

`make test-m1` passes. Each test inserts something invalid and expects the specific `psycopg.errors.*` class for the rule it breaks, and valid rows must still succeed.

## Run

```
make start      # Postgres, once
make test-m1
```

The test run rebuilds a separate `shopledger_test` database from your migration file each time.

## Optional conceptual hints

- Which rule is a column constraint and which one involves more than one column?
- What should happen to child rows when a parent row is deleted? There is more than one defensible answer. Decide per relationship.
- Run `make psql`, then `\d products` to inspect what you have built.
