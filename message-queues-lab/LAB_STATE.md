# Lab State

Topic: Message queues (producer/consumer, RabbitMQ, acks, retries, dead letters, idempotency)
Difficulty: Beginner
Stack: Python 3.12, uv, pytest, pika, RabbitMQ 4 (Docker Compose)

## Milestones

- [ ] 1. Why queues: in-process producer and consumer (brief: docs/milestone-1.md)
- [ ] 2. RabbitMQ basics: durable publish and consume
- [ ] 3. Acknowledgements and crash safety (debug an auto-ack worker)
- [ ] 4. Retries, poison messages, and a dead-letter queue
- [ ] 5. Final integration: at-least-once delivery without duplicate emails

## Current Milestone

Milestone 1: Why queues (src/mailroom/checkout.py, src/mailroom/local_queue.py, `make test-m1`)

## Completed Concepts

None yet.

## Known Issues

- Setup note for Milestone 2: pika 1.5 deprecates `BlockingConnection` in favor of the
  thread-safe `pika.Connection`. Build the Milestone 2 code on the new API.

## Current Focus

Read docs/concepts.md and docs/milestone-1.md, then implement `place_order_async` and
`run_email_worker`.

## Last Validation

Scaffold: `make test-m1` shows 2 baseline tests passing and 9 Milestone 1 tests failing on
the TODO stubs (expected). RabbitMQ starts healthy via `make start`.

## Next Action

Implement Milestone 1 and run `make test-m1`, then `make demo-m1`.
