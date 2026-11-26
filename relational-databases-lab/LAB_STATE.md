# Lab State

Topic: Relational databases (schema design, indexes, query plans, transactions)
Difficulty: Intermediate
Stack: Python 3.12, uv, pytest, psycopg 3, PostgreSQL 17 (Docker Compose)

## Milestones

- [ ] 1. Schema design and integrity
- [ ] 2. Queries and joins
- [ ] 3. Indexing and query plans
- [ ] 4. Transactions and concurrency
- [ ] 5. Final integration: idempotent checkout under failure

## Current Milestone

Milestone 1: Schema design and integrity (brief: docs/milestone-1.md)

## Completed Concepts

None yet.

## Known Issues

- db/migrations/001_schema.sql is an intentionally weak stub; `make test-m1` fails until the rules are implemented.

## Current Focus

Read docs/milestone-1.md and the tests, then complete 001_schema.sql.

## Last Validation

Scaffold created. Baseline M1 tests verified to fail on the stub.

## Next Action

Complete Milestone 1 and run `make test-m1`.
