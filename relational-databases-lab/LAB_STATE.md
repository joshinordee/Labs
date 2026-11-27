# Lab State

Topic: Relational databases (schema design, indexes, query plans, transactions)
Difficulty: Intermediate
Stack: Python 3.12, uv, pytest, psycopg 3, PostgreSQL 17 (Docker Compose)

## Milestones

- [x] 1. Schema design and integrity (32/32 tests pass; knowledge checkpoint pending)
- [ ] 2. Queries and joins
- [ ] 3. Indexing and query plans
- [ ] 4. Transactions and concurrency
- [ ] 5. Final integration: idempotent checkout under failure

## Current Milestone

Milestone 1 complete, answering its knowledge checkpoint. Milestone 2 (Queries and joins) is next and not yet built.

## Completed Concepts

- Constraints: NOT NULL, UNIQUE, CHECK, PRIMARY/FOREIGN KEY
- ON DELETE choices (RESTRICT vs CASCADE)
- Column defaults

## Known Issues

Review notes on 001_schema.sql, none blocking:
- `products.stock` is NUMERIC; it should be INTEGER (tests do not catch this yet).
- Money columns are NUMERIC with no scale; NUMERIC(12, 2) is safer.
- `order_items` uses UNIQUE instead of a PRIMARY KEY.
- Foreign-key columns are not indexed (revisit in Milestone 3).

## Current Focus

Knowledge checkpoint: why not FLOAT for money; why CASCADE vs RESTRICT per relationship.

## Last Validation

Milestone 1: `make test-m1` passed, 32 tests.

## Next Action

Answer the checkpoint, then unlock Milestone 2.
