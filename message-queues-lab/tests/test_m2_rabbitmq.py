"""Milestone 2: publish EmailJobs to RabbitMQ and consume them, durably.

These tests need the broker running: `make start`.
"""

import json

import pytest
from pika.adapters.thread_safe_connection import Channel

from mailroom.config import get_rabbitmq_settings
from mailroom.models import EmailJob
from mailroom.rabbitmq_queue import (
    MalformedMessageError,
    connect_to_rabbitmq,
    consume_next_email_job,
    declare_email_jobs_queue,
    deserialize_email_job,
    publish_email_job,
    serialize_email_job,
)
from rabbitmq_helpers import (
    fetch_queue_info_from_management_api,
    make_email_job,
    restart_broker_and_wait_until_reachable,
    wait_until_queue_holds,
)

PERSISTENT_DELIVERY_MODE = 2


# --- Messages are bytes on the wire ---


def test_a_job_survives_a_serialize_and_deserialize_round_trip() -> None:
    email_job = make_email_job(1)

    message_body = serialize_email_job(email_job)

    assert isinstance(message_body, bytes)
    assert deserialize_email_job(message_body) == email_job


def test_serialized_jobs_are_plain_json_that_other_services_could_read() -> None:
    email_job = make_email_job(1)

    payload = json.loads(serialize_email_job(email_job))

    assert payload == {
        "job_id": "job-1",
        "order_id": "order-1",
        "recipient": "customer1@example.com",
        "template": "order_confirmation",
    }


@pytest.mark.parametrize(
    "bad_message_body",
    [
        pytest.param(b"not json at all", id="not-json"),
        pytest.param(b"\xff\xfe\x00", id="not-utf8"),
        pytest.param(b'["a", "list"]', id="json-but-not-an-object"),
        pytest.param(b'{"job_id": "job-1"}', id="missing-fields"),
        pytest.param(
            b'{"job_id": "j", "order_id": "o", "recipient": "r", "template": "t", "extra": 1}',
            id="unexpected-field",
        ),
    ],
)
def test_deserializing_a_bad_message_raises_malformed_message_error(
    bad_message_body: bytes,
) -> None:
    with pytest.raises(MalformedMessageError):
        deserialize_email_job(bad_message_body)


# --- Declaring the queue ---


def test_declared_queue_is_durable(rabbitmq_channel: Channel, test_queue_name: str) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)

    queue_info = fetch_queue_info_from_management_api(test_queue_name)

    assert queue_info["durable"] is True


def test_declaring_the_queue_twice_is_safe(rabbitmq_channel: Channel, test_queue_name: str) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)


# --- Publishing and consuming ---


def test_a_published_job_comes_out_the_other_end(
    rabbitmq_channel: Channel, test_queue_name: str
) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)
    email_job = make_email_job(1)

    publish_email_job(rabbitmq_channel, test_queue_name, email_job)
    wait_until_queue_holds(rabbitmq_channel, test_queue_name, expected_message_count=1)

    assert consume_next_email_job(rabbitmq_channel, test_queue_name) == email_job


def test_consuming_from_an_empty_queue_returns_none(
    rabbitmq_channel: Channel, test_queue_name: str
) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)

    assert consume_next_email_job(rabbitmq_channel, test_queue_name) is None


def test_jobs_come_out_in_the_order_they_were_published(
    rabbitmq_channel: Channel, test_queue_name: str
) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)
    published_jobs = [make_email_job(number) for number in range(1, 4)]
    for email_job in published_jobs:
        publish_email_job(rabbitmq_channel, test_queue_name, email_job)
    wait_until_queue_holds(
        rabbitmq_channel, test_queue_name, expected_message_count=len(published_jobs)
    )

    consumed_jobs: list[EmailJob] = []
    for _ in published_jobs:
        consumed_job = consume_next_email_job(rabbitmq_channel, test_queue_name)
        assert consumed_job is not None
        consumed_jobs.append(consumed_job)

    assert consumed_jobs == published_jobs
    assert consume_next_email_job(rabbitmq_channel, test_queue_name) is None


def test_consumed_jobs_are_removed_from_the_queue(
    rabbitmq_channel: Channel, test_queue_name: str
) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)
    publish_email_job(rabbitmq_channel, test_queue_name, make_email_job(1))
    wait_until_queue_holds(rabbitmq_channel, test_queue_name, expected_message_count=1)

    consume_next_email_job(rabbitmq_channel, test_queue_name)

    assert consume_next_email_job(rabbitmq_channel, test_queue_name) is None


def test_published_messages_are_marked_persistent(
    rabbitmq_channel: Channel, test_queue_name: str
) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)
    publish_email_job(rabbitmq_channel, test_queue_name, make_email_job(1))
    wait_until_queue_holds(rabbitmq_channel, test_queue_name, expected_message_count=1)

    # Read the raw message so we can inspect its properties. The message goes back to the
    # queue when this test's connection closes, because it is never acknowledged.
    method_frame, properties, _body = rabbitmq_channel.basic_get(
        queue=test_queue_name, auto_ack=False
    )

    assert method_frame is not None, "the published message never reached the queue"
    assert properties.delivery_mode == PERSISTENT_DELIVERY_MODE


# --- The reason for all of this ---


def test_published_jobs_survive_a_broker_restart(
    rabbitmq_channel: Channel, test_queue_name: str
) -> None:
    declare_email_jobs_queue(rabbitmq_channel, test_queue_name)
    email_job = make_email_job(1)
    publish_email_job(rabbitmq_channel, test_queue_name, email_job)
    # Publishing is fire-and-forget: make sure the broker really has the message before
    # restarting it, or the test would be checking a race instead of durability.
    wait_until_queue_holds(rabbitmq_channel, test_queue_name, expected_message_count=1)

    restart_broker_and_wait_until_reachable()

    connection = connect_to_rabbitmq(get_rabbitmq_settings())
    try:
        channel = connection.channel()
        assert consume_next_email_job(channel, test_queue_name) == email_job
    finally:
        connection.close()
