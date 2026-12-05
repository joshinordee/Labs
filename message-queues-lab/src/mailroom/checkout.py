"""The shop's checkout step: save the order, then make sure a confirmation email goes out."""

import threading
import uuid

from mailroom.email_provider import FakeEmailProvider
from mailroom.local_queue import EmailJobQueue
from mailroom.models import EmailJob, Order

ORDER_CONFIRMATION_TEMPLATE = "order_confirmation"


class OrderStore:
    """Stands in for the orders table in the shop's database."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._orders: dict[str, Order] = {}

    def save(self, order: Order) -> None:
        with self._lock:
            self._orders[order.order_id] = order

    def get(self, order_id: str) -> Order | None:
        with self._lock:
            return self._orders.get(order_id)


def build_confirmation_email_job(order: Order) -> EmailJob:
    return EmailJob(
        job_id=uuid.uuid4().hex,
        order_id=order.order_id,
        recipient=order.customer_email,
        template=ORDER_CONFIRMATION_TEMPLATE,
    )


def place_order(order: Order, order_store: OrderStore, email_provider: FakeEmailProvider) -> None:
    """The current production checkout. It sends the email synchronously.

    The customer waits for the email provider on every checkout, and if the provider is
    down, checkout raises even though the order was already saved.
    """
    order_store.save(order)
    email_job = build_confirmation_email_job(order)
    email_provider.send(
        recipient=email_job.recipient,
        template=email_job.template,
        order_id=email_job.order_id,
    )


def place_order_async(order: Order, order_store: OrderStore, email_jobs: EmailJobQueue) -> None:
    """Checkout that hands the email off to a queue instead of sending it.

    Requirements:
    - Save the order.
    - Enqueue exactly one order-confirmation EmailJob for it.
    - Return without waiting for the email to be sent, and without touching the provider.
    """
    # TODO(Milestone 1): implement asynchronous checkout.
    raise NotImplementedError("Milestone 1: implement place_order_async")
