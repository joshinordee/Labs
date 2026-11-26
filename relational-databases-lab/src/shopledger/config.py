import os

# Local-only development credentials; they match docker-compose.yml.
DEFAULT_DATABASE_URL = "postgresql://shopledger:shopledger@localhost:5433/shopledger"


def get_database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
