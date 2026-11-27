# Lab State

Topic: Relational databases (schema design, indexes, query plans, transactions)
Difficulty: Intermediate
Stack: Python 3.12, uv, pytest, psycopg 3, PostgreSQL 17 (Docker Compose)

## Milestones

- [x] 1. Schema design and integrity (32/32 tests pass; checkpoint done)
- [ ] 2. Queries and joins (brief: docs/milestone-2.md)
- [ ] 3. Indexing and query plans
- [ ] 4. Transactions and concurrency
- [ ] 5. Final integration: idempotent checkout under failure

## Current Milestone

Milestone 2: Queries and joins (src/shopledger/reports.py, `make test-m2`)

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

Read docs/milestone-2.md, then implement the four report queries in reports.py.

## Last Validation

Milestone 1: `make test-m1` passed, 32 tests. Milestone 1 checkpoint answered (float precision, CASCADE vs RESTRICT).

## Next Action

Implement Milestone 2 and run `make test-m2`.
