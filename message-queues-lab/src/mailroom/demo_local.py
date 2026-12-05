"""Milestone 1 demo: synchronous checkout vs queued checkout. Run with `make demo-m1`."""

import threading
import time

from mailroom.checkout import OrderStore, place_order, place_order_async
from mailroom.email_provider import FakeEmailProvider
from mailroom.local_queue import STOP_WORKER, EmailJobQueue, WorkerReport, run_email_worker
from mailroom.models import Order

ORDER_COUNT = 5
EMAIL_LATENCY_SECONDS = 0.5


def make_orders(count: int) -> list[Order]:
    orders = []
    for number in range(1, count + 1):
        orders.append(
            Order(
                order_id=f"order-{number}",
                customer_email=f"customer{number}@example.com",
                total_cents=1999,
            )
        )
    return orders


def demo_synchronous_checkout(orders: list[Order]) -> None:
    email_provider = FakeEmailProvider(latency_seconds=EMAIL_LATENCY_SECONDS)
    order_store = OrderStore()

    started_at = time.perf_counter()
    for order in orders:
        place_order(order, order_store, email_provider)
    checkout_seconds = time.perf_counter() - started_at

    print(f"Synchronous: {len(orders)} checkouts took {checkout_seconds:.2f}s")


def demo_queued_checkout(orders: list[Order]) -> None:
    email_provider = FakeEmailProvider(latency_seconds=EMAIL_LATENCY_SECONDS)
    order_store = OrderStore()
    email_jobs: EmailJobQueue = EmailJobQueue()
    worker_reports: list[WorkerReport] = []

    def run_worker_and_keep_report() -> None:
        try:
            worker_reports.append(run_email_worker(email_jobs, email_provider))
        except NotImplementedError as error:
            print(f"Worker:      not implemented yet ({error})")

    worker_thread = threading.Thread(target=run_worker_and_keep_report)
    worker_thread.start()

    started_at = time.perf_counter()
    try:
        for order in orders:
            place_order_async(order, order_store, email_jobs)
    finally:
        # Always stop the worker, or the demo would hang if checkout raised.
        email_jobs.put(STOP_WORKER)
    checkout_seconds = time.perf_counter() - started_at
    print(f"Queued:      {len(orders)} checkouts took {checkout_seconds:.2f}s")

    worker_thread.join()
    if not worker_reports:
        return
    total_seconds = time.perf_counter() - started_at
    sent_count = len(worker_reports[0].sent_job_ids)
    print(f"             worker sent {sent_count} emails in the background ({total_seconds:.2f}s)")


def main() -> None:
    orders = make_orders(ORDER_COUNT)
    print(f"Email provider latency: {EMAIL_LATENCY_SECONDS}s per email\n")
    demo_synchronous_checkout(orders)
    try:
        demo_queued_checkout(orders)
    except NotImplementedError as error:
        print(f"Queued:      not implemented yet ({error})")


if __name__ == "__main__":
    main()
