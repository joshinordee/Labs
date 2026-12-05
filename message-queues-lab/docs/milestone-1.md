# Milestone 1: Why queues (in-process producer and consumer)

## Scenario

Support tickets are piling up: "checkout spins for ages" and "checkout failed but I was
charged". Both trace back to `place_order` in `src/mailroom/checkout.py`, which calls the
email provider inline. Your lead asks you to take email out of the checkout path.

Before bringing in a broker, prove the idea inside one Python process using the standard
library's thread-safe `queue.Queue`.

## Objective

1. **Producer:** implement `place_order_async` in `src/mailroom/checkout.py`.
2. **Consumer:** implement `run_email_worker` in `src/mailroom/local_queue.py`.

## Files

| File | What to do |
|---|---|
| `src/mailroom/checkout.py` | Read `place_order` (the baseline). Implement `place_order_async`. |
| `src/mailroom/local_queue.py` | Read `StopWorker`, `EmailJobQueue`, `WorkerReport`. Implement `run_email_worker`. |
| `src/mailroom/email_provider.py` | Read only. Note which exception it raises on failure. |
| `tests/test_m1_local_queue.py` | Read the tests to see exactly what is expected. |

## Expected behavior

- Checkout saves the order, enqueues one confirmation job, and returns right away, even if
  the email provider is slow or down.
- The worker sends jobs in the order they were enqueued.
- An empty queue is not a reason to stop. The worker waits for more work.
- A job that fails to send is recorded in the report, and the worker moves on.
- The worker stops when it takes a `StopWorker` off the queue. Anything put on the queue
  after that stays there.

## Acceptance criteria

`make test-m1` passes (11 tests; the two `baseline` tests already pass).

Then run `make demo-m1` to see the timing difference for yourself.

## Hints (only if you want them)

- Read the `queue.Queue` docs and find a method that **waits** when the queue is empty.
- Which exception class should the worker catch? Look at the class hierarchy in
  `email_provider.py`. Catching more than you need hides real bugs.
- How does the worker tell a job apart from the stop signal?

## Think about this before Milestone 2

Kill the process while there are 1,000 jobs on the queue. What happens to them?
