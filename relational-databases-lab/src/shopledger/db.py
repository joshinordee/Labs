import psycopg

from shopledger.config import get_database_url

CONNECT_TIMEOUT_SECONDS = 5


def connect(database_url: str | None = None, *, autocommit: bool = False) -> psycopg.Connection:
    """Open a connection, failing fast if Postgres is not reachable.

    With autocommit=False (the default) psycopg opens a transaction on the first
    statement, and nothing is saved until you call connection.commit().
    """
    if database_url is None:
        database_url = get_database_url()
    return psycopg.connect(
        database_url,
        autocommit=autocommit,
        connect_timeout=CONNECT_TIMEOUT_SECONDS,
    )
