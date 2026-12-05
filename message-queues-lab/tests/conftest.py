import pytest

from mailroom.checkout import OrderStore
from mailroom.email_provider import FakeEmailProvider
from mailroom.local_queue import EmailJobQueue


@pytest.fixture
def order_store() -> OrderStore:
    return OrderStore()


@pytest.fixture
def email_provider() -> FakeEmailProvider:
    return FakeEmailProvider()


@pytest.fixture
def email_jobs() -> EmailJobQueue:
    return EmailJobQueue()
