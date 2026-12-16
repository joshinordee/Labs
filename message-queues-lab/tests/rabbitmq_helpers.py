"""Helpers for tests that talk to the real RabbitMQ broker."""

import base64
import json
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pika
from pika.adapters.thread_safe_connection import Channel
from pika.exceptions import AMQPConnectionError

from mailroom.config import get_rabbitmq_settings
from mailroom.models import EmailJob
from mailroom.rabbitmq_queue import connect_to_rabbitmq

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BROKER_RESTART_TIMEOUT_SECONDS = 90
MANAGEMENT_API_TIMEOUT_SECONDS = 10
MESSAGE_ARRIVAL_TIMEOUT_SECONDS = 5


def make_email_job(number: int) -> EmailJob:
    return EmailJob(
        job_id=f"job-{number}",
        order_id=f"order-{number}",
        recipient=f"customer{number}@example.com",
        template="order_confirmation",
    )


def connect_or_fail_with_hint() -> pika.Connection:
    try:
        return connect_to_rabbitmq(get_rabbitmq_settings())
    except AMQPConnectionError:
        raise AssertionError("RabbitMQ is not reachable. Start it with `make start`.") from None


def delete_queue(queue_name: str) -> None:
    """Remove a test queue and its messages. Deleting a missing queue is not an error."""
    connection = connect_or_fail_with_hint()
    try:
        connection.channel().queue_delete(queue=queue_name)
    finally:
        connection.close()


def wait_until_queue_holds(channel: Channel, queue_name: str, expected_message_count: int) -> None:
    """Block until the broker reports `expected_message_count` ready messages in the queue.

    `basic_publish` hands the message to a background I/O thread and returns at once, so the
    broker may not have it yet. A fixed sleep would be flaky; polling is not.
    """
    deadline = time.monotonic() + MESSAGE_ARRIVAL_TIMEOUT_SECONDS
    while True:
        queue_state = channel.queue_declare(queue=queue_name, passive=True)
        message_count = queue_state.method.message_count
        if message_count == expected_message_count:
            return
        if time.monotonic() > deadline:
            raise AssertionError(
                f"expected {expected_message_count} message(s) in {queue_name!r}, "
                f"the broker reports {message_count}"
            )
        time.sleep(0.05)


def restart_broker_and_wait_until_reachable() -> None:
    subprocess.run(
        ["docker", "compose", "restart", "rabbitmq"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
    )
    deadline = time.monotonic() + BROKER_RESTART_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        try:
            connection = connect_to_rabbitmq(get_rabbitmq_settings())
        except AMQPConnectionError:
            time.sleep(1)
            continue
        connection.close()
        return
    raise AssertionError("RabbitMQ did not come back after the restart")


def fetch_queue_info_from_management_api(queue_name: str) -> dict:
    """Ask the broker's HTTP API how it sees a queue (for example, whether it is durable)."""
    settings = get_rabbitmq_settings()
    amqp_url = urllib.parse.urlparse(settings.amqp_url)
    credentials = f"{amqp_url.username}:{amqp_url.password}".encode()
    request = urllib.request.Request(
        f"{settings.management_url}/api/queues/%2F/{urllib.parse.quote(queue_name, safe='')}",
        headers={"Authorization": "Basic " + base64.b64encode(credentials).decode()},
    )

    deadline = time.monotonic() + MANAGEMENT_API_TIMEOUT_SECONDS
    while True:
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            # The management API can lag a moment behind a freshly declared queue.
            if error.code != 404 or time.monotonic() > deadline:
                raise
            time.sleep(0.5)
