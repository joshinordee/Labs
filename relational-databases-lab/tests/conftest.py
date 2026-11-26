from collections.abc import Iterator

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from shopledger.config import get_database_url
from shopledger.db import connect
from shopledger.migrate import rebuild_schema

# Tests run against their own database so they never wipe data in the dev database.
TEST_DATABASE_NAME = "shopledger_test"


def create_test_database_if_missing(base_database_url: str) -> None:
    maintenance_url = make_conninfo(base_database_url, dbname="postgres")
    try:
        admin_connection = connect(maintenance_url, autocommit=True)
    except psycopg.OperationalError as error:
        pytest.exit(
            f"Cannot reach Postgres. Run `make start` first.\n{error}",
            returncode=2,
        )

    with admin_connection:
        existing_database = admin_connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DATABASE_NAME,)
        ).fetchone()
        if existing_database is None:
            admin_connection.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DATABASE_NAME))
            )


@pytest.fixture(scope="session")
def test_database_url() -> str:
    """Create the test database if needed and build a fresh schema from db/migrations."""
    base_database_url = get_database_url()
    create_test_database_if_missing(base_database_url)
    test_url = make_conninfo(base_database_url, dbname=TEST_DATABASE_NAME)
    rebuild_schema(test_url)
    return test_url


@pytest.fixture
def connection(test_database_url: str) -> Iterator[psycopg.Connection]:
    """An autocommit connection to a database with every table emptied.

    Autocommit matters here: a failed statement must not poison later statements
    in the same test, because many tests expect an error and then keep going.
    """
    with connect(test_database_url, autocommit=True) as test_connection:
        table_rows = test_connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall()
        table_names = [sql.Identifier(row[0]) for row in table_rows]
        if table_names:
            table_list = sql.SQL(", ").join(table_names)
            test_connection.execute(
                sql.SQL("TRUNCATE {} RESTART IDENTITY CASCADE").format(table_list)
            )
        yield test_connection
