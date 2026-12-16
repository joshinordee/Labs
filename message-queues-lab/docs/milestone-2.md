# Milestone 2: RabbitMQ basics (durable publish and consume)

## Scenario

The in-process queue from Milestone 1 fixed checkout latency, but you wrote down its flaw
yourself: the jobs live in one Python process's memory. A deploy, a crash, or an out-of-memory
kill loses every unsent confirmation email, silently.

Your lead wants the queue moved out of the app into a **broker**, a separate server whose whole
job is holding messages. You will use RabbitMQ, already defined in `docker-compose.yml`.

## Concepts first

RabbitMQ speaks AMQP. A producer never writes to a queue directly:

```mermaid
flowchart LR
    P[Producer] -- "publish(exchange, routing key, body)" --> X{Exchange}
    X -- "routes by key" --> Q[(Queue)]
    Q -- "basic_get / deliver" --> C[Consumer]
```

- **Exchange:** the entry point for publishes. It decides which queue(s) get a copy. Every
  broker has a built-in *default exchange* (named `""`) that routes a message to the queue
  whose name equals the message's routing key. That is all you need for now.
- **Queue:** where messages wait, in order. A queue must exist before it can receive messages.
- **Message:** a body of bytes plus properties (headers about the message).
- **Channel:** a lightweight session inside one TCP connection. You publish and consume
  through a channel.

**Two kinds of "durable".** Surviving a broker restart takes two separate settings, and each
protects against a different loss:

| Setting lives on | Protects |
|---|---|
| The **queue** | The queue itself still exists after a restart |
| Each **message** | The message is written to disk, not only held in memory |

If you get only one of them right, the failure is silent. Part of this milestone is
discovering which failure looks like what.

## Objective

Implement five functions in `src/mailroom/rabbitmq_queue.py`:

1. `declare_email_jobs_queue`
2. `serialize_email_job`
3. `deserialize_email_job`
4. `publish_email_job`
5. `consume_next_email_job`

## Files

| File | What to do |
|---|---|
| `src/mailroom/rabbitmq_queue.py` | Implement the five `TODO(Milestone 2)` functions. `connect_to_rabbitmq` is done for you. |
| `src/mailroom/models.py` | Read `EmailJob`. It is the message you are sending. |
| `tests/test_m2_rabbitmq.py` | Read the tests to see exactly what is expected. |
| `tests/rabbitmq_helpers.py` | Read `wait_until_queue_holds` and note why it is needed. |

## Expected behavior

- A job goes into the queue as bytes and comes back out equal to the original.
- The bytes are a format other languages can read, not Python-only.
- A body that is not a valid `EmailJob` raises `MalformedMessageError`, never a raw
  `json`/`TypeError`/`KeyError`. Message bodies come from outside your process.
- Declaring the queue twice is harmless.
- Jobs come out in the order they went in, and a consumed job is gone from the queue.
- Consuming from an empty queue returns `None` instead of blocking.
- **The queue and its messages survive a broker restart.**

## Acceptance criteria

1. Start the broker: `make start`
2. `make test-m2` passes (15 tests). One test restarts the RabbitMQ container, so the run
   takes a few seconds longer than Milestone 1's.
3. Open the management UI (`make ui`, login `mailroom` / `mailroom`) and find your queue
   while a test is paused or after publishing from a Python shell. Can you see the message
   count change?

## Hints (only if you want them)

- Everything you need is on the `channel` object. The pika docs list `queue_declare`,
  `basic_publish`, and `basic_get`. Look at their parameters one by one.
- With the default exchange, what value does `routing_key` take to reach your queue?
- Which standard-library module gives you a language-neutral text format for a dict?
  `dataclasses.asdict` turns an `EmailJob` into one.
- Message properties are passed as `pika.BasicProperties(...)`. Which property marks a
  message persistent? Look at the `pika.DeliveryMode` enum.
- Several things can go wrong when parsing untrusted bytes. List them before writing the
  `try`/`except`.

## Think about this before Milestone 3

1. `publish_email_job` returns before the broker has the message. What would you need to
   know that the publish succeeded, and what could go wrong without it?
2. `consume_next_email_job` tells the broker the message is handled the moment it is
   delivered. What happens to the job if the worker crashes one line later?
