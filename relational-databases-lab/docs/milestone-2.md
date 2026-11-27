# Milestone 2: Queries and joins

## Scenario

The business wants its first reports from the order data: who has never bought anything, how revenue moves month to month, which products sell best in each category, and what each customer is worth. A teammate's first attempts returned numbers that looked plausible but were wrong, with customers missing and orders double-counted. Write the queries correctly.

## Objective

Implement the four functions in `src/shopledger/reports.py`. Each runs one SQL query and returns dataclasses from `src/shopledger/models.py`. `fetch_all` is provided.

## Files

- Edit: `src/shopledger/reports.py`
- Read: `src/shopledger/models.py` (the shape of each result) and `tests/test_m2_reports.py` (the dataset is small enough to check by hand)

## Shared business rule

**Revenue orders** are orders with status `paid` or `shipped`. Pending and cancelled orders never count towards revenue, units sold, or spending. An order's value is the sum of `quantity * unit_price` over its line items.

## Functions

**`find_customers_without_orders(connection)`**
Customers who have never placed an order of any status, ordered by customer id.

**`monthly_revenue(connection, minimum_revenue)`**
One row per calendar month, ordered by month, with:
- `month`: the first day of that month, as a `date`
- `order_count`: the number of revenue orders placed that month
- `revenue`: the revenue of those orders

Only months with `revenue >= minimum_revenue` appear. Months with no revenue orders do not appear.

**`top_products_per_category(connection, top_n)`**
For each category, the `top_n` best-selling products by units sold, ordered by category, then position. Ties are broken by SKU alphabetically, so positions are never shared (1, 2, 3, never 1, 1, 3). Products that never sold do not appear. Raise `ValueError` if `top_n` is below 1.

**`customer_spending_summary(connection)`**
One row for every customer, ordered by customer id, with the number of revenue orders, total spent, and average order value (total divided by order count). A customer with no revenue orders still appears, with `0`, `0`, and `None`.

## Acceptance criteria

`make test-m2` passes. All values must match the hand-computed dataset in the tests.

## Run

```
make test-m2
```

## Optional conceptual hints

- A report can look fine and still be wrong. Check one row by hand against the dataset.
- Joining orders to their line items turns one row per order into one row per line item. Which aggregates does that distort, and which are immune?
- With a `LEFT JOIN`, does it matter whether a filter sits in `ON` or in `WHERE`?
- A window function ranks rows without collapsing them, unlike `GROUP BY`.
- Pass values as query parameters (`%s`). Never build SQL by formatting strings.
