"""Milestone 1: move email sending out of checkout and onto an in-process queue."""

import queue
import time

import pytest

from helpers import make_order, start_worker_in_background
from mailroom.checkout import (
    ORDER_CONFIRMATION_TEMPLATE,
    OrderStore,
    place_order,
    place_order_async,
)
from mailroom.email_provider import FakeEmailProvider, ProviderUnavailableError, SentEmail
from mailroom.local_queue import STOP_WORKER, EmailJobQueue
from mailroom.models import EmailJob

# Generous upper bound for anything that should be "instant", so slow CI machines pass.
FAST_ENOUGH_SECONDS = 0.2
WORKER_TIMEOUT_SECONDS = 5


def take_only_job(email_jobs: EmailJobQueue) -> EmailJob:
    queued_item = email_jobs.get_nowait()
    assert email_jobs.empty(), "checkout should enqueue exactly one job per order"
    assert isinstance(queued_item, EmailJob), f"expected an EmailJob, got {queued_item!r}"
    return queued_item


# --- Baseline: the problem this milestone solves (these already pass) ---


def test_baseline_sync_checkout_is_as_slow_as_the_email_provider(order_store: OrderStore) -> None:
    slow_provider = FakeEmailProvider(latency_seconds=0.3)

    started_at = time.perf_counter()
    place_order(make_order(1), order_store, slow_provider)

    assert time.perf_counter() - started_at >= 0.3


def test_baseline_sync_checkout_fails_when_the_email_provider_is_down(
    order_store: OrderStore, email_provider: FakeEmailProvider
) -> None:
    email_provider.go_down()

    with pytest.raises(ProviderUnavailableError):
        place_order(make_order(1), order_store, email_provider)


# --- Producer: place_order_async ---


def test_async_checkout_saves_the_order_and_enqueues_one_confirmation_job(
    order_store: OrderStore, email_jobs: EmailJobQueue
) -> None:
    order = make_order(1)

    place_order_async(order, order_store, email_jobs)

    assert order_store.get(order.order_id) == order
    email_job = take_only_job(email_jobs)
    assert email_job.order_id == order.order_id
    assert email_job.recipient == order.customer_email
    assert email_job.template == ORDER_CONFIRMATION_TEMPLATE
    assert email_job.job_id, "every job needs a job_id"


def test_async_checkout_gives_each_job_a_unique_job_id(
    order_store: OrderStore, email_jobs: EmailJobQueue
) -> None:
    place_order_async(make_order(1), order_store, email_jobs)
    place_order_async(make_order(2), order_store, email_jobs)

    first_job = email_jobs.get_nowait()
    second_job = email_jobs.get_nowait()
    assert isinstance(first_job, EmailJob)
    assert isinstance(second_job, EmailJob)
    assert first_job.job_id != second_job.job_id


def test_async_checkout_does_not_wait_for_the_email_provider(
    order_store: OrderStore, email_jobs: EmailJobQueue
) -> None:
    order = make_order(1)

    started_at = time.perf_counter()
    place_order_async(order, order_store, email_jobs)
    elapsed_seconds = time.perf_counter() - started_at

    assert elapsed_seconds < FAST_ENOUGH_SECONDS, (
        f"checkout took {elapsed_seconds:.2f}s; it should only enqueue the job"
    )


def test_async_checkout_succeeds_while_the_email_provider_is_down(
    order_store: OrderStore, email_provider: FakeEmailProvider, email_jobs: EmailJobQueue
) -> None:
    email_provider.go_down()
    order = make_order(1)

    place_order_async(order, order_store, email_jobs)

    assert order_store.get(order.order_id) == order
    assert email_jobs.qsize() == 1


# --- Consumer: run_email_worker ---


def test_worker_sends_every_job_in_the_order_it_was_enqueued(
    order_store: OrderStore, email_provider: FakeEmailProvider, email_jobs: EmailJobQueue
) -> None:
    orders = [make_order(number) for number in range(1, 4)]
    for order in orders:
        place_order_async(order, order_store, email_jobs)
    queued_job_ids = [job.job_id for job in list(email_jobs.queue) if isinstance(job, EmailJob)]
    email_jobs.put(STOP_WORKER)

    report = start_worker_in_background(email_jobs, email_provider).result(
        timeout=WORKER_TIMEOUT_SECONDS
    )

    assert email_provider.sent_emails == [
        SentEmail(
            recipient=order.customer_email,
            template=ORDER_CONFIRMATION_TEMPLATE,
            order_id=order.order_id,
        )
        for order in orders
    ]
    assert report.sent_job_ids == queued_job_ids
    assert report.failed_job_ids == []


def test_worker_keeps_going_after_a_job_fails(
    order_store: OrderStore, email_provider: FakeEmailProvider, email_jobs: EmailJobQueue
) -> None:
    orders = [make_order(number) for number in range(1, 4)]
    failing_order = orders[1]
    email_provider.fail_for_recipient(failing_order.customer_email)
    for order in orders:
        place_order_async(order, order_store, email_jobs)
    queued_jobs = [job for job in list(email_jobs.queue) if isinstance(job, EmailJob)]
    email_jobs.put(STOP_WORKER)

    report = start_worker_in_background(email_jobs, email_provider).result(
        timeout=WORKER_TIMEOUT_SECONDS
    )

    sent_order_ids = [sent_email.order_id for sent_email in email_provider.sent_emails]
    assert sent_order_ids == [orders[0].order_id, orders[2].order_id]
    assert report.sent_job_ids == [queued_jobs[0].job_id, queued_jobs[2].job_id]
    assert report.failed_job_ids == [queued_jobs[1].job_id]


def test_worker_waits_for_new_jobs_instead_of_exiting_when_the_queue_is_empty(
    order_store: OrderStore, email_provider: FakeEmailProvider, email_jobs: EmailJobQueue
) -> None:
    report_future = start_worker_in_background(email_jobs, email_provider)

    time.sleep(0.3)
    if report_future.done():
        # Re-raise the worker's own exception, if it crashed, for a clearer failure.
        report_future.result()
    assert not report_future.done(), "the worker exited while the queue was empty"

    order = make_order(1)
    place_order_async(order, order_store, email_jobs)
    email_jobs.put(STOP_WORKER)

    report = report_future.result(timeout=WORKER_TIMEOUT_SECONDS)
    assert [sent_email.order_id for sent_email in email_provider.sent_emails] == [order.order_id]
    assert len(report.sent_job_ids) == 1


def test_worker_stops_at_the_stop_signal_and_leaves_later_items_on_the_queue(
    order_store: OrderStore, email_provider: FakeEmailProvider, email_jobs: EmailJobQueue
) -> None:
    place_order_async(make_order(1), order_store, email_jobs)
    email_jobs.put(STOP_WORKER)
    place_order_async(make_order(2), order_store, email_jobs)

    report = start_worker_in_background(email_jobs, email_provider).result(
        timeout=WORKER_TIMEOUT_SECONDS
    )

    assert len(report.sent_job_ids) == 1
    assert email_jobs.qsize() == 1, "jobs enqueued after the stop signal belong to a later worker"


def test_checkout_stays_fast_while_a_slow_worker_sends_in_the_background(
    order_store: OrderStore, email_jobs: EmailJobQueue
) -> None:
    slow_provider = FakeEmailProvider(latency_seconds=0.1)
    report_future = start_worker_in_background(email_jobs, slow_provider)
    orders = [make_order(number) for number in range(1, 6)]

    started_at = time.perf_counter()
    for order in orders:
        place_order_async(order, order_store, email_jobs)
    checkout_seconds = time.perf_counter() - started_at
    email_jobs.put(STOP_WORKER)

    # Five sends at 0.1s each take at least 0.5s; checkout must not have waited for them.
    assert checkout_seconds < FAST_ENOUGH_SECONDS
    report = report_future.result(timeout=WORKER_TIMEOUT_SECONDS)
    assert len(report.sent_job_ids) == len(orders)
    with pytest.raises(queue.Empty):
        email_jobs.get_nowait()
