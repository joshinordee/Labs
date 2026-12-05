# Message queues: concepts

## The problem

Checkout does two things: save the order, then email a confirmation. The email provider is
a third-party API. It takes about half a second per call and is sometimes down.

If checkout calls it directly (synchronously):

- **Latency adds up.** The customer waits for the email provider on every checkout.
- **Failures spread.** If the provider is down, checkout fails, even though the email is
  not what the customer is paying for.
- **Load spikes hit everything.** A flash sale sends 10x the orders, and the email provider's
  rate limit becomes checkout's rate limit.

A queue breaks that coupling. Checkout writes a small message ("send confirmation for
order 42") and returns. A separate worker reads messages and does the slow, failure-prone
work at its own pace.

```mermaid
flowchart LR
    C[Checkout<br/>producer] -- publish EmailJob --> Q[(Queue)]
    Q -- deliver --> W1[Email worker<br/>consumer]
    Q -- deliver --> W2[Email worker<br/>consumer]
    W1 --> P[Email provider]
    W2 --> P
```

## The parts

| Part | Role in Mailroom |
|---|---|
| **Message** | One `EmailJob`: small and self-contained, with an id. |
| **Producer** | Checkout. It publishes messages and moves on. |
| **Queue** | Holds messages in order until a consumer takes them. |
| **Broker** | The server that owns the queues (RabbitMQ, from Milestone 2). |
| **Consumer / worker** | Takes a message, does the work, reports success or failure. |

## What you gain

- **Fast producers:** checkout time no longer includes email time.
- **Isolation:** the provider can be down while checkout keeps working. Messages wait.
- **Load leveling:** a burst of orders becomes a longer queue, not a pile of errors.
- **Scaling:** add workers to drain the queue faster.

## What you pay

- **Eventual, not immediate:** the email goes out "soon", not "before checkout returns".
- **More moving parts:** a broker to run, monitor, and keep durable.
- **Harder failure questions:** what if the worker crashes mid-job? What if a message can
  never succeed? What if the same message is delivered twice? Milestones 3 to 5 cover these.

## Failure modes to keep in mind

- The process holding an in-memory queue restarts: everything in it is gone.
- A worker crashes after taking a message but before finishing it.
- A "poison" message fails every time and blocks or loops forever.
- A message is delivered twice, so the work happens twice.
- Producers outpace consumers for long enough that the queue grows without bound.

## How a job flows (Milestone 1)

```mermaid
sequenceDiagram
    participant Customer
    participant Checkout
    participant Queue
    participant Worker
    participant Provider as Email provider
    Customer->>Checkout: place order
    Checkout->>Checkout: save order
    Checkout->>Queue: put EmailJob
    Checkout-->>Customer: order confirmed (fast)
    Worker->>Queue: get (waits if empty)
    Queue-->>Worker: EmailJob
    Worker->>Provider: send email (slow, may fail)
```
