"""Milestone 1: the database must refuse bad data on its own.

Each test attempts something a buggy application could do and checks that
Postgres rejects it with the specific error class that names the broken rule.
"""

from decimal import Decimal

import psycopg
import pytest

from helpers import insert_customer, insert_order, insert_order_item, insert_product

# --- Valid data must still work -------------------------------------------------


def test_valid_rows_are_accepted(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    product_id = insert_product(connection)
    order_id = insert_order(connection, customer_id)
    insert_order_item(connection, order_id, product_id, quantity=2)

    item_count = connection.execute("SELECT count(*) FROM order_items").fetchone()
    assert item_count == (1,)


def test_new_order_defaults_to_pending_with_a_creation_time(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    order_id = insert_order(connection, customer_id)

    row = connection.execute(
        "SELECT status, created_at FROM orders WHERE id = %s", (order_id,)
    ).fetchone()
    assert row is not None
    status, created_at = row
    assert status == "pending"
    assert created_at is not None


def test_new_customer_gets_a_creation_time(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)

    row = connection.execute(
        "SELECT created_at FROM customers WHERE id = %s", (customer_id,)
    ).fetchone()
    assert row is not None
    assert row[0] is not None


# --- Money must be exact ---------------------------------------------------------


@pytest.mark.parametrize(
    ("table_name", "column_name"),
    [("products", "price"), ("order_items", "unit_price")],
)
def test_money_columns_use_an_exact_numeric_type(
    connection: psycopg.Connection, table_name: str, column_name: str
) -> None:
    row = connection.execute(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = %s AND column_name = %s",
        (table_name, column_name),
    ).fetchone()
    assert row == ("numeric",)


def test_price_round_trips_without_rounding_error(connection: psycopg.Connection) -> None:
    product_id = insert_product(connection, price=Decimal("19.99"))

    row = connection.execute("SELECT price FROM products WHERE id = %s", (product_id,)).fetchone()
    assert row == (Decimal("19.99"),)


# --- NOT NULL --------------------------------------------------------------------


def test_customer_email_is_required(connection: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.NotNullViolation):
        connection.execute("INSERT INTO customers (email, name) VALUES (NULL, 'Ada')")


def test_customer_name_is_required(connection: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.NotNullViolation):
        connection.execute("INSERT INTO customers (email, name) VALUES ('ada@example.com', NULL)")


def test_product_price_is_required(connection: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.NotNullViolation):
        connection.execute(
            "INSERT INTO products (sku, name, category, price, stock) "
            "VALUES ('SKU-1', 'Widget', 'gadgets', NULL, 5)"
        )


def test_order_must_have_a_customer(connection: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.NotNullViolation):
        connection.execute("INSERT INTO orders (customer_id) VALUES (NULL)")


def test_order_status_cannot_be_explicitly_null(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    with pytest.raises(psycopg.errors.NotNullViolation):
        connection.execute(
            "INSERT INTO orders (customer_id, status) VALUES (%s, NULL)", (customer_id,)
        )


def test_order_item_quantity_is_required(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    product_id = insert_product(connection)
    order_id = insert_order(connection, customer_id)
    with pytest.raises(psycopg.errors.NotNullViolation):
        connection.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
            "VALUES (%s, %s, NULL, 19.99)",
            (order_id, product_id),
        )


# --- UNIQUE ----------------------------------------------------------------------


def test_customer_email_must_be_unique(connection: psycopg.Connection) -> None:
    insert_customer(connection, email="ada@example.com")
    with pytest.raises(psycopg.errors.UniqueViolation):
        insert_customer(connection, email="ada@example.com")


def test_product_sku_must_be_unique(connection: psycopg.Connection) -> None:
    insert_product(connection, sku="SKU-1")
    with pytest.raises(psycopg.errors.UniqueViolation):
        insert_product(connection, sku="SKU-1")


def test_same_product_cannot_appear_twice_in_one_order(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    product_id = insert_product(connection)
    order_id = insert_order(connection, customer_id)
    insert_order_item(connection, order_id, product_id)
    with pytest.raises(psycopg.errors.UniqueViolation):
        insert_order_item(connection, order_id, product_id)


# --- CHECK -----------------------------------------------------------------------


def test_product_price_cannot_be_negative(connection: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        insert_product(connection, price=Decimal("-0.01"))


def test_product_price_can_be_zero(connection: psycopg.Connection) -> None:
    insert_product(connection, price=Decimal("0.00"))


def test_product_stock_cannot_be_negative(connection: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        insert_product(connection, stock=-1)


@pytest.mark.parametrize("bad_quantity", [0, -3])
def test_order_item_quantity_must_be_positive(
    connection: psycopg.Connection, bad_quantity: int
) -> None:
    customer_id = insert_customer(connection)
    product_id = insert_product(connection)
    order_id = insert_order(connection, customer_id)
    with pytest.raises(psycopg.errors.CheckViolation):
        insert_order_item(connection, order_id, product_id, quantity=bad_quantity)


def test_order_item_unit_price_cannot_be_negative(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    product_id = insert_product(connection)
    order_id = insert_order(connection, customer_id)
    with pytest.raises(psycopg.errors.CheckViolation):
        insert_order_item(connection, order_id, product_id, unit_price=Decimal("-1.00"))


@pytest.mark.parametrize("allowed_status", ["pending", "paid", "shipped", "cancelled"])
def test_order_accepts_each_allowed_status(
    connection: psycopg.Connection, allowed_status: str
) -> None:
    customer_id = insert_customer(connection)
    connection.execute(
        "INSERT INTO orders (customer_id, status) VALUES (%s, %s)",
        (customer_id, allowed_status),
    )


def test_order_rejects_unknown_status(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    with pytest.raises(psycopg.errors.CheckViolation):
        connection.execute(
            "INSERT INTO orders (customer_id, status) VALUES (%s, 'refunded')", (customer_id,)
        )


# --- FOREIGN KEYS and ON DELETE ---------------------------------------------------


def test_order_must_reference_an_existing_customer(connection: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        insert_order(connection, customer_id=999_999)


def test_order_item_must_reference_an_existing_order(connection: psycopg.Connection) -> None:
    product_id = insert_product(connection)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        insert_order_item(connection, order_id=999_999, product_id=product_id)


def test_order_item_must_reference_an_existing_product(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    order_id = insert_order(connection, customer_id)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        insert_order_item(connection, order_id, product_id=999_999)


def test_customer_with_orders_cannot_be_deleted(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    insert_order(connection, customer_id)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        connection.execute("DELETE FROM customers WHERE id = %s", (customer_id,))


def test_product_that_was_sold_cannot_be_deleted(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    product_id = insert_product(connection)
    order_id = insert_order(connection, customer_id)
    insert_order_item(connection, order_id, product_id)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        connection.execute("DELETE FROM products WHERE id = %s", (product_id,))


def test_deleting_an_order_deletes_its_line_items(connection: psycopg.Connection) -> None:
    customer_id = insert_customer(connection)
    product_id = insert_product(connection)
    order_id = insert_order(connection, customer_id)
    insert_order_item(connection, order_id, product_id)

    connection.execute("DELETE FROM orders WHERE id = %s", (order_id,))

    remaining_items = connection.execute("SELECT count(*) FROM order_items").fetchone()
    assert remaining_items == (0,)
