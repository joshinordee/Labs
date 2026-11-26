# Relational database concepts used in this lab

A short reference. Read it once, then come back when a milestone mentions a term you don't know.

| Concept | One-line version |
|---|---|
| Table / row / column | Data is stored as rows that all share the same typed columns. |
| Primary key | The column(s) that uniquely identify a row. |
| Foreign key | A column that must match a primary key in another table. The database refuses dangling references. |
| Constraint | A rule the database enforces on every write: NOT NULL, UNIQUE, CHECK, FOREIGN KEY. |
| Normalization | Store each fact once, then reference it by key instead of copying it. |
| Index (B-tree) | A sorted side structure that lets the database find rows without scanning the whole table. |
| Query planner | Chooses how to execute your SQL, using table statistics. `EXPLAIN` shows the plan. |
| Transaction | A group of statements that succeeds or fails as one unit. |
| ACID | Atomicity, Consistency, Isolation, Durability. |
| MVCC | Postgres keeps several versions of a row, so readers don't block writers. |
| Isolation level | Which anomalies concurrent transactions are allowed to see. |
| Lock | Makes concurrent writers to the same row take turns. Opposite lock orders cause deadlocks. |

## The ShopLedger domain

See the ER diagram and checkout sequence in the [README](../README.md).

Milestone briefs are added to this folder one at a time as you unlock them.
