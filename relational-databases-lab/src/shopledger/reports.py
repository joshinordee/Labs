"""Milestone 2: reporting queries.

Write the SQL for each function. The row-mapping helper is provided.
Read docs/milestone-2.md for the exact rules, then run `make test-m2`.
"""

from collections.abc import Sequence
from decimal import Decimal

import psycopg
from psycopg.rows import class_row

from shopledger.models import Customer, CustomerSpending, MonthlyRevenue, TopProduct

# Business rule shared by every revenue report: only orders in these statuses count.
# Pass it to your SQL as a parameter, for example `status = ANY(%s)`.
REVENUE_ORDER_STATUSES = ["paid", "shipped"]


def fetch_all[RowType](
    connection: psycopg.Connection,
    row_class: type[RowType],
    query: str,
    parameters: Sequence[object] = (),
) -> list[RowType]:
    """Run a query and build one `row_class` per row.

    Each result column is passed to the dataclass as a keyword argument named
    after the column, so your column names (or `AS` aliases) must match the
    field names in models.py exactly.
    """
    with connection.cursor(row_factory=class_row(row_class)) as cursor:
        cursor.execute(query, parameters)
        return cursor.fetchall()


def find_customers_without_orders(connection: psycopg.Connection) -> list[Customer]:
    with connection.cursor(row_factory=class_row(Customer)) as cur:
        cur.execute(
            '''
            SELECT c.id, c.name, c.email
            FROM customers c
            LEFT JOIN orders o ON c.id = o.customer_id
            WHERE o.id IS NULL
            ORDER BY o.customer_id
            '''
        )
        return cur.fetchall()


def monthly_revenue(
    connection: psycopg.Connection, minimum_revenue: Decimal
) -> list[MonthlyRevenue]:
    raise NotImplementedError("TODO(M2): write the query, then run it with fetch_all")


def top_products_per_category(connection: psycopg.Connection, top_n: int) -> list[TopProduct]:
    raise NotImplementedError("TODO(M2): write the query, then run it with fetch_all")


def customer_spending_summary(connection: psycopg.Connection) -> list[CustomerSpending]:
    raise NotImplementedError("TODO(M2): write the query, then run it with fetch_all")
