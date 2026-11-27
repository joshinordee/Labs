"""Milestone 2: reporting queries, checked against a small hand-computed dataset.

The dataset (built by the `dataset` fixture) is small enough to verify on paper.
Revenue orders are those with status 'paid' or 'shipped': O1, O2, O3, O5, O6.
O4 and O8 are cancelled and O7 is pending, so they must never count.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

import psycopg
import pytest

from helpers import insert_customer, insert_product
from shopledger.models import Customer, CustomerSpending, MonthlyRevenue, TopProduct
from shopledger.reports import (
    customer_spending_summary,
    find_customers_without_orders,
    monthly_revenue,
    top_products_per_category,
)


@dataclass(frozen=True)
class Dataset:
    ada_id: int
    grace_id: int
    linus_id: int
    margaret_id: int
    dennis_id: int


def insert_order_with_items(
    connection: psycopg.Connection,
    customer_id: int,
    status: str,
    created_at: datetime,
    items: list[tuple[int, int, Decimal]],
) -> None:
    """Insert an order and its (product_id, quantity, unit_price) line items."""
    order_row = connection.execute(
        "INSERT INTO orders (customer_id, status, created_at) VALUES (%s, %s, %s) RETURNING id",
        (customer_id, status, created_at),
    ).fetchone()
    assert order_row is not None
    order_id = order_row[0]
    for product_id, quantity, unit_price in items:
        connection.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
            "VALUES (%s, %s, %s, %s)",
            (order_id, product_id, quantity, unit_price),
        )


@pytest.fixture
def dataset(connection: psycopg.Connection) -> Dataset:
    ada_id = insert_customer(connection, "ada@example.com", "Ada Lovelace")
    grace_id = insert_customer(connection, "grace@example.com", "Grace Hopper")
    linus_id = insert_customer(connection, "linus@example.com", "Linus Torvalds")
    margaret_id = insert_customer(connection, "margaret@example.com", "Margaret Hamilton")
    dennis_id = insert_customer(connection, "dennis@example.com", "Dennis Ritchie")

    # (sku, category, price). TOY-1 is never sold.
    catalog = [
        ("GAD-1", "gadgets", Decimal("10.00")),
        ("GAD-2", "gadgets", Decimal("20.00")),
        ("GAD-3", "gadgets", Decimal("5.00")),
        ("BOOK-1", "books", Decimal("15.00")),
        ("BOOK-2", "books", Decimal("12.50")),
        ("BOOK-3", "books", Decimal("9.00")),
        ("TOY-1", "toys", Decimal("8.00")),
    ]
    product_ids: dict[str, int] = {}
    for sku, category, price in catalog:
        product_ids[sku] = insert_product(connection, sku=sku, price=price, category=category)

    gad1, gad2, gad3 = product_ids["GAD-1"], product_ids["GAD-2"], product_ids["GAD-3"]
    book1, book2, book3 = product_ids["BOOK-1"], product_ids["BOOK-2"], product_ids["BOOK-3"]

    # O1: 35.00
    insert_order_with_items(
        connection, ada_id, "paid", datetime(2025, 1, 10, 12, 0),
        [(gad1, 2, Decimal("10.00")), (book1, 1, Decimal("15.00"))],
    )  # fmt: skip
    # O2: 20.00
    insert_order_with_items(
        connection, ada_id, "shipped", datetime(2025, 1, 25, 12, 0),
        [(gad2, 1, Decimal("20.00"))],
    )  # fmt: skip
    # O3: 70.00
    insert_order_with_items(
        connection, grace_id, "paid", datetime(2025, 2, 10, 12, 0),
        [(gad1, 3, Decimal("10.00")), (gad3, 3, Decimal("5.00")), (book2, 2, Decimal("12.50"))],
    )  # fmt: skip
    # O4: cancelled, would be 100.00
    insert_order_with_items(
        connection, grace_id, "cancelled", datetime(2025, 2, 20, 12, 0),
        [(gad2, 5, Decimal("20.00"))],
    )  # fmt: skip
    # O5: 40.00
    insert_order_with_items(
        connection, linus_id, "shipped", datetime(2025, 3, 5, 12, 0),
        [(book1, 1, Decimal("15.00")), (book2, 2, Decimal("12.50"))],
    )  # fmt: skip
    # O6: 33.00
    insert_order_with_items(
        connection, linus_id, "paid", datetime(2025, 3, 15, 12, 0),
        [(gad3, 1, Decimal("5.00")), (gad1, 1, Decimal("10.00")), (book3, 2, Decimal("9.00"))],
    )  # fmt: skip
    # O7: pending, would be 50.00
    insert_order_with_items(
        connection, dennis_id, "pending", datetime(2025, 3, 20, 12, 0),
        [(book2, 4, Decimal("12.50"))],
    )  # fmt: skip
    # O8: cancelled, alone in April
    insert_order_with_items(
        connection, dennis_id, "cancelled", datetime(2025, 4, 10, 12, 0),
        [(gad1, 1, Decimal("10.00"))],
    )  # fmt: skip

    return Dataset(ada_id, grace_id, linus_id, margaret_id, dennis_id)


# --- find_customers_without_orders ------------------------------------------------


def test_customers_without_orders_means_no_order_of_any_status(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    # Dennis has only pending and cancelled orders, which still counts as having orders.
    customers = find_customers_without_orders(connection)

    assert customers == [Customer(dataset.margaret_id, "margaret@example.com", "Margaret Hamilton")]


# --- monthly_revenue --------------------------------------------------------------


def test_monthly_revenue_counts_orders_not_line_items(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    report = monthly_revenue(connection, minimum_revenue=Decimal("0"))

    assert report == [
        MonthlyRevenue(date(2025, 1, 1), order_count=2, revenue=Decimal("55.00")),
        MonthlyRevenue(date(2025, 2, 1), order_count=1, revenue=Decimal("70.00")),
        MonthlyRevenue(date(2025, 3, 1), order_count=2, revenue=Decimal("73.00")),
    ]


def test_monthly_revenue_omits_months_with_only_cancelled_orders(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    report = monthly_revenue(connection, minimum_revenue=Decimal("0"))

    assert date(2025, 4, 1) not in [row.month for row in report]


def test_monthly_revenue_minimum_filters_whole_months(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    report = monthly_revenue(connection, minimum_revenue=Decimal("60"))

    assert [row.month for row in report] == [date(2025, 2, 1), date(2025, 3, 1)]


def test_monthly_revenue_minimum_is_inclusive(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    report = monthly_revenue(connection, minimum_revenue=Decimal("73.00"))

    assert [row.month for row in report] == [date(2025, 3, 1)]


def test_monthly_revenue_returns_nothing_when_no_month_qualifies(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    assert monthly_revenue(connection, minimum_revenue=Decimal("1000")) == []


# --- top_products_per_category ----------------------------------------------------


def test_top_two_products_per_category(connection: psycopg.Connection, dataset: Dataset) -> None:
    report = top_products_per_category(connection, top_n=2)

    assert report == [
        TopProduct("books", 1, "BOOK-2", 4),
        TopProduct("books", 2, "BOOK-1", 2),
        TopProduct("gadgets", 1, "GAD-1", 6),
        TopProduct("gadgets", 2, "GAD-3", 4),
    ]


def test_ties_are_broken_by_sku_so_positions_are_never_shared(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    # BOOK-1 and BOOK-3 both sold 2 units. Alphabetical SKU decides.
    report = top_products_per_category(connection, top_n=3)

    books = [row for row in report if row.category == "books"]
    assert [(row.position_in_category, row.sku) for row in books] == [
        (1, "BOOK-2"),
        (2, "BOOK-1"),
        (3, "BOOK-3"),
    ]


def test_products_that_never_sold_are_not_listed(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    report = top_products_per_category(connection, top_n=10)

    assert "toys" not in [row.category for row in report]


def test_units_from_cancelled_and_pending_orders_do_not_count(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    report = top_products_per_category(connection, top_n=10)

    units_by_sku = {row.sku: row.units_sold for row in report}
    assert units_by_sku["GAD-2"] == 1  # the 5 cancelled units are excluded
    assert units_by_sku["BOOK-2"] == 4  # the 4 pending units are excluded


@pytest.mark.parametrize("invalid_top_n", [0, -1])
def test_top_products_rejects_non_positive_limits(
    connection: psycopg.Connection, dataset: Dataset, invalid_top_n: int
) -> None:
    with pytest.raises(ValueError):
        top_products_per_category(connection, top_n=invalid_top_n)


# --- customer_spending_summary ----------------------------------------------------


def test_customer_spending_summary_for_every_customer(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    summary = customer_spending_summary(connection)

    assert summary == [
        CustomerSpending(dataset.ada_id, "ada@example.com", 2, Decimal("55.00"), Decimal("27.50")),
        CustomerSpending(dataset.grace_id, "grace@example.com", 1, Decimal("70.00"), Decimal("70")),
        CustomerSpending(
            dataset.linus_id, "linus@example.com", 2, Decimal("73.00"), Decimal("36.5")
        ),
        CustomerSpending(dataset.margaret_id, "margaret@example.com", 0, Decimal("0"), None),
        CustomerSpending(dataset.dennis_id, "dennis@example.com", 0, Decimal("0"), None),
    ]


def test_customers_with_only_non_revenue_orders_are_still_listed(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    summary = customer_spending_summary(connection)

    assert dataset.dennis_id in [row.customer_id for row in summary]


def test_average_order_value_is_per_order_not_per_line_item(
    connection: psycopg.Connection, dataset: Dataset
) -> None:
    # Ada has 2 orders with 3 line items in total: 55.00 / 2 orders, not 55.00 / 3 items.
    summary = customer_spending_summary(connection)

    ada = next(row for row in summary if row.customer_id == dataset.ada_id)
    assert ada.average_order_value == Decimal("27.50")
