from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    order_id: str
    customer_email: str
    total_cents: int


@dataclass(frozen=True)
class EmailJob:
    """A request to send one email. This is the message that travels through the queue.

    It carries only what the worker needs, not the whole Order: messages should be small
    and self-contained so the worker never has to ask the checkout service for more.
    """

    # Unique per job, so failures and (later) duplicate deliveries can be traced.
    job_id: str
    order_id: str
    recipient: str
    template: str
