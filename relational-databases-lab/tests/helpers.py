"""Row-insertion helpers shared by the test modules."""

from decimal import Decimal

import psycopg


def insert_customer(
    connection: psycopg.Connection,
    email: str = "ada@example.com",
    name: str = "Ada Lovelace",
) -> int:
    row = connection.execute(
        "INSERT INTO customers (email, name) VALUES (%s, %s) RETURNING id",
        (email, name),
    ).fetchone()
    assert row is not None
    return row[0]


def insert_product(
    connection: psycopg.Connection,
    sku: str = "SKU-1",
    price: Decimal = Decimal("19.99"),
    stock: int = 10,
    category: str = "gadgets",
) -> int:
    row = connection.execute(
        "INSERT INTO products (sku, name, category, price, stock) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (sku, "Widget", category, price, stock),
    ).fetchone()
    assert row is not None
    return row[0]


def insert_order(connection: psycopg.Connection, customer_id: int) -> int:
    row = connection.execute(
        "INSERT INTO orders (customer_id) VALUES (%s) RETURNING id",
        (customer_id,),
    ).fetchone()
    assert row is not None
    return row[0]


def insert_order_item(
    connection: psycopg.Connection,
    order_id: int,
    product_id: int,
    quantity: int = 1,
    unit_price: Decimal = Decimal("19.99"),
) -> None:
    connection.execute(
        "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
        "VALUES (%s, %s, %s, %s)",
        (order_id, product_id, quantity, unit_price),
    )
