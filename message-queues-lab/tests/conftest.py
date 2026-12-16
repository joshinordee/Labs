import logging
from collections.abc import Iterator

import pytest
from pika.adapters.thread_safe_connection import Channel
from pika.exceptions import AMQPError

from mailroom.checkout import OrderStore
from mailroom.email_provider import FakeEmailProvider
from mailroom.local_queue import EmailJobQueue
from rabbitmq_helpers import connect_or_fail_with_hint, delete_queue

# While the broker restarts, pika logs a long stack of connection errors per retry. That is
# expected here, and it would bury the real assertion message when a test fails.
logging.getLogger("pika").setLevel(logging.CRITICAL)

# A dedicated queue, so tests never touch the real `email_jobs` queue you experiment with.
TEST_QUEUE_NAME = "mailroom.test.email_jobs"


@pytest.fixture
def order_store() -> OrderStore:
    return OrderStore()


@pytest.fixture
def email_provider() -> FakeEmailProvider:
    return FakeEmailProvider()


@pytest.fixture
def email_jobs() -> EmailJobQueue:
    return EmailJobQueue()


@pytest.fixture
def test_queue_name() -> Iterator[str]:
    """A clean queue name for one test; the queue is deleted before and after the test.

    Deleting first matters: a queue left over from an earlier run (or from a wrong
    declaration) would otherwise leak into this test.
    """
    delete_queue(TEST_QUEUE_NAME)
    yield TEST_QUEUE_NAME
    delete_queue(TEST_QUEUE_NAME)


@pytest.fixture
def rabbitmq_channel(test_queue_name: str) -> Iterator[Channel]:
    connection = connect_or_fail_with_hint()
    yield connection.channel()
    try:
        connection.close()
    except AMQPError:
        # The broker-restart test kills this connection from underneath us.
        pass
