# ShopLedger: Relational Databases Lab

A hands-on lab on relational databases using Python and PostgreSQL. You work on a small e-commerce order system and fix real problems with schema design, queries, indexes, and concurrency.

Level: intermediate. You should already be comfortable with `SELECT` and `JOIN`.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (Python 3.12 is pinned in `.python-version`)
- Docker with Docker Compose
- GNU Make

## Setup

```bash
make setup     # install Python dependencies
make start     # start PostgreSQL 17 and wait until it is healthy
make test-m1   # run the current milestone's tests
```

Postgres listens on `127.0.0.1:5433` with local-only development credentials (see `docker-compose.yml`). To change the port, copy `.env.example` to `.env` and edit it. If you do, also export `DATABASE_URL` in your shell.

## Commands

| Command | What it does |
|---|---|
| `make setup` | Install dependencies (`uv sync`) |
| `make start` | Start Postgres and wait for the health check |
| `make stop` | Stop Postgres. Your data volume is kept |
| `make logs` | Follow Postgres logs |
| `make psql` | Open a `psql` shell in the dev database |
| `make reset-db` | Drop and recreate the dev database's `public` schema, then apply `db/migrations/*.sql` |
| `make test` | Run all tests |
| `make test-m1` / `make test-m2` | Run one milestone's tests |
| `make lint` / `make format` | Ruff check and format |
| `make clean` | **Destructive:** stop Postgres and delete its data volume |

Tests use a separate `shopledger_test` database, which is rebuilt from the migration files on every run. They never touch the dev database.

## How the lab works

There are five milestones. They are revealed one at a time, and each has a brief in `docs/` and automated tests that define "done". Progress is tracked in [LAB_STATE.md](LAB_STATE.md).

1. Schema design and integrity
2. Queries and joins
3. Indexing and query plans
4. Transactions and concurrency
5. Final integration: idempotent checkout under failure

Start with [docs/concepts.md](docs/concepts.md), then [docs/milestone-1.md](docs/milestone-1.md).

## Architecture

```mermaid
erDiagram
    customers ||--o{ orders : places
    orders ||--|{ order_items : contains
    products ||--o{ order_items : "appears in"
    customers {
        bigint id PK
        text email UK
        text name
        timestamptz created_at
    }
    products {
        bigint id PK
        text sku UK
        text category
        numeric price
        int stock
    }
    orders {
        bigint id PK
        bigint customer_id FK
        text status
        timestamptz created_at
    }
    order_items {
        bigint order_id FK
        bigint product_id FK
        int quantity
        numeric unit_price
    }
```

Checkout flow you will build and harden in milestones 4 and 5:

```mermaid
sequenceDiagram
    participant Client
    participant App as place_order()
    participant DB as PostgreSQL
    Client->>App: checkout(customer, items, idempotency key)
    App->>DB: BEGIN
    App->>DB: reserve stock
    App->>DB: insert order and order_items
    App->>DB: COMMIT (all or nothing)
    DB-->>App: ok, serialization failure, or deadlock
    App-->>Client: order id (the same one on a retry)
```

## Project layout

```
db/migrations/   SQL schema files, applied in filename order
docs/            concept notes and milestone briefs
src/shopledger/  config, connection helper, migration runner, models, reports (more modules arrive with later milestones)
tests/           acceptance tests per milestone
```
