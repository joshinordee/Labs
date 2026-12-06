"""An in-process email queue: checkout produces jobs, a worker thread consumes them.

Milestone 1. No broker yet: the "queue" is Python's thread-safe `queue.Queue`, which lives
in this process's memory.
"""

import queue
from dataclasses import dataclass, field

from mailroom.email_provider import FakeEmailProvider, EmailProviderError
from mailroom.models import EmailJob


@dataclass(frozen=True)
class StopWorker:
    """Put this on the queue to tell the worker to shut down.

    The queue is first-in, first-out, so every job enqueued before the
    StopWorker is processed before the worker exits.
    """


STOP_WORKER = StopWorker()

# What travels through the in-process queue: email jobs, plus the shutdown signal.
EmailJobQueue = queue.Queue[EmailJob | StopWorker]


@dataclass
class WorkerReport:
    """What the worker did, in the order it did it."""

    sent_job_ids: list[str] = field(default_factory=list)
    failed_job_ids: list[str] = field(default_factory=list)


def run_email_worker(email_jobs: EmailJobQueue, email_provider: FakeEmailProvider) -> WorkerReport:
    """Send the email for each job on the queue, until a StopWorker arrives.

    Callers usually run this in a background thread. Requirements:
    - Process jobs one at a time, in the order they were enqueued.
    - When the queue is empty, wait for more work. An empty queue does not mean "done".
    - If sending one job fails with an EmailProviderError, record its job_id in
      `failed_job_ids` and keep going. One bad job must not stop the worker.
    - Return the report once a StopWorker is taken off the queue.
    """
    report = WorkerReport()
    while True:
        job = email_jobs.get()

        if job is STOP_WORKER:
            break

        try:
            email_provider.send(
                job.recipient,
                job.template,
                job.order_id
            )
        except EmailProviderError:
            report.failed_job_ids.append(job.job_id)
        else:
            report.sent_job_ids.append(job.job_id)

    return report
