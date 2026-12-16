# Lab State

Topic: Message queues (producer/consumer, RabbitMQ, acks, retries, dead letters, idempotency)
Difficulty: Beginner
Stack: Python 3.12, uv, pytest, pika, RabbitMQ 4 (Docker Compose)

## Milestones

- [x] 1. Why queues: in-process producer and consumer (brief: docs/milestone-1.md)
- [x] 2. RabbitMQ basics: durable publish and consume (brief: docs/milestone-2.md)
- [ ] 3. Acknowledgements and crash safety (debug an auto-ack worker)
- [ ] 4. Retries, poison messages, and a dead-letter queue
- [ ] 5. Final integration: at-least-once delivery without duplicate emails

## Current Milestone

Milestone 3: Acknowledgements and crash safety (not yet introduced or scaffolded).

## Completed Concepts

- Producer/consumer split: enqueueing records intent, a worker does the slow work later
- Blocking `queue.Queue.get()` and a sentinel (`StopWorker`) to end a worker loop
- Failed sends are exceptions to catch per job, so one bad job does not stop the worker
- Reports identify jobs by `job_id`, not by copying the whole message
- Default exchange + routing key = queue name; a wrong key silently drops the message
- Two-part durability: durable queue AND persistent messages
- JSON over UTF-8 as a language-neutral wire format
- Untrusted message bodies: translate every parse/shape failure into one
  `MalformedMessageError` (exact key-set check via set difference)
- Channel ownership: functions borrow the caller's channel, never open/close connections

## Misconceptions to revisit in Milestone 3

- Learner said an auto-acked job lost to a worker crash is "on the disk". It is gone:
  auto-ack deletes it from the broker on delivery. Persistence protects against broker
  crashes, not consumer crashes.

## Open review items (optional, Milestone 2 code)

- `MalformedMessageError` messages lack context ("missing fields: ...")
- Rename unused `header_frame` to `_properties`; ruff I001 import order
- Field value types are not validated (e.g. `"order_id": null` is accepted)

## Known Issues

- `pika.BlockingConnection` is deprecated in pika 1.5.1 (it warns on construction). The lab
  uses the thread-safe `pika.Connection`. Its `basic_publish` returns before the broker has
  the message, which the Milestone 2 tests account for with `wait_until_queue_holds`.
- RabbitMQ 4 rejects non-durable, non-exclusive queues outright.

## Current Focus

Milestone 2 done. Knowledge checkpoint answered (see misconception above).

## Last Validation

2026-12-16: `make test` 26/26 pass (M1 11, M2 15, including broker restart).
ruff: one I001 import-order issue in src/mailroom/rabbitmq_queue.py.

## Next Action

Commit Milestone 2 (only message-queues-lab/ files) once the learner approves, then
scaffold and introduce Milestone 3.
