# Lab State

Topic: Message queues (producer/consumer, RabbitMQ, acks, retries, dead letters, idempotency)
Difficulty: Beginner
Stack: Python 3.12, uv, pytest, pika, RabbitMQ 4 (Docker Compose)

## Milestones

- [x] 1. Why queues: in-process producer and consumer (brief: docs/milestone-1.md)
- [ ] 2. RabbitMQ basics: durable publish and consume
- [ ] 3. Acknowledgements and crash safety (debug an auto-ack worker)
- [ ] 4. Retries, poison messages, and a dead-letter queue
- [ ] 5. Final integration: at-least-once delivery without duplicate emails

## Current Milestone

Milestone 1 knowledge checkpoint (tests pass), then Milestone 2: RabbitMQ basics.

## Completed Concepts

- Producer/consumer split: enqueueing records intent, a worker does the slow work later
- Blocking `queue.Queue.get()` and a sentinel (`StopWorker`) to end a worker loop
- Failed sends are exceptions to catch per job, so one bad job does not stop the worker
- Reports identify jobs by `job_id`, not by copying the whole message

## Known Issues

- Setup note for Milestone 2: pika 1.5 deprecates `BlockingConnection` in favor of the
  thread-safe `pika.Connection`. Build the Milestone 2 code on the new API.

## Current Focus

Answer the Milestone 1 checkpoint questions: a crash between saving the order and
enqueueing the job, and what happens to queued jobs when the process dies.

## Last Validation

Milestone 1: all 11 tests pass and ruff is clean.

## Next Action

Finish the checkpoint, run `make demo-m1`, then start Milestone 2.
