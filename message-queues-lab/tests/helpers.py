import threading
from concurrent.futures import Future

from mailroom.email_provider import FakeEmailProvider
from mailroom.local_queue import EmailJobQueue, WorkerReport, run_email_worker
from mailroom.models import Order


def make_order(number: int) -> Order:
    return Order(
        order_id=f"order-{number}",
        customer_email=f"customer{number}@example.com",
        total_cents=1000 + number,
    )


def start_worker_in_background(
    email_jobs: EmailJobQueue, email_provider: FakeEmailProvider
) -> Future[WorkerReport]:
    """Run the worker on a daemon thread and return a Future for its report.

    Tests wait on the Future with a timeout, so a worker that never stops fails the
    test instead of hanging the whole run. Daemon threads do not block pytest's exit.
    """
    report_future: Future[WorkerReport] = Future()

    def run_worker_and_store_outcome() -> None:
        try:
            report = run_email_worker(email_jobs, email_provider)
        except Exception as error:  # Surface any worker crash in the test that waits on it.
            report_future.set_exception(error)
            return
        report_future.set_result(report)

    threading.Thread(target=run_worker_and_store_outcome, daemon=True).start()
    return report_future
