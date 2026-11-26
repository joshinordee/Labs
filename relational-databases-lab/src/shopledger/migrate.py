"""Rebuild the lab database schema from db/migrations/*.sql.

Run with `make reset-db`. This DROPS the `public` schema, so it refuses to touch
any database that is not on the local machine.
"""

from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict

from shopledger.config import get_database_url
from shopledger.db import connect

# src/shopledger/migrate.py -> project root is three levels up from this file.
MIGRATIONS_DIRECTORY = Path(__file__).resolve().parents[2] / "db" / "migrations"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def refuse_non_local_database(database_url: str) -> None:
    connection_settings = conninfo_to_dict(database_url)
    # No host in the URL means libpq uses a local unix socket.
    host = connection_settings.get("host", "localhost")
    if host not in LOCAL_HOSTS:
        raise RuntimeError(
            f"Refusing to reset the schema on non-local host {host!r}. "
            "This command is only for the local lab database."
        )


def apply_all_migrations(connection: psycopg.Connection) -> None:
    migration_files = sorted(MIGRATIONS_DIRECTORY.glob("*.sql"))
    for migration_file in migration_files:
        # One execute() call with no parameters runs the whole file as a single
        # implicit transaction, so a failing statement leaves nothing half-applied.
        connection.execute(migration_file.read_text())


def rebuild_schema(database_url: str) -> None:
    refuse_non_local_database(database_url)
    with connect(database_url, autocommit=True) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
        apply_all_migrations(connection)


def main() -> None:
    database_url = get_database_url()
    rebuild_schema(database_url)
    print(f"Schema rebuilt from {MIGRATIONS_DIRECTORY}")


if __name__ == "__main__":
    main()
