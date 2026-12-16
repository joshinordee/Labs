"""EmailJob messages on a real broker (RabbitMQ).

Milestone 2. The queue now lives in the RabbitMQ server, a separate process, so it can
outlive the Python process that publishes to it.
"""

import pika
import json
from dataclasses import asdict, fields
from pika.adapters.thread_safe_connection import Channel

from mailroom.config import RabbitMQSettings
from mailroom.models import EmailJob

# Where the shop's email jobs go in production. Tests pass their own queue name.
EMAIL_JOBS_QUEUE = "email_jobs"


class MalformedMessageError(ValueError):
    """A message body could not be turned back into an EmailJob."""


def connect_to_rabbitmq(settings: RabbitMQSettings) -> pika.Connection:
    return pika.Connection(pika.URLParameters(settings.amqp_url))


def declare_email_jobs_queue(channel: Channel, queue_name: str) -> None:
    """Make sure the queue exists on the broker, and that it survives a broker restart.

    Producers and consumers both call this on startup, so calling it repeatedly with the
    same arguments must be safe.
    """
    # TODO(Milestone 2): declare the queue.
    channel.queue_declare(
        queue=queue_name,
        durable=True
    )




def serialize_email_job(email_job: EmailJob) -> bytes:
    """Turn an EmailJob into the bytes that travel through the broker.

    The broker only moves bytes. Use a format that a consumer written in another language
    could read too, not one that only Python understands.
    """
    return json.dumps(asdict(email_job)).encode("utf-8")


def deserialize_email_job(message_body: bytes) -> EmailJob:
    """Turn a message body back into an EmailJob.

    Raises MalformedMessageError, and nothing else, if the bytes cannot become a valid
    EmailJob. Message bodies come from outside this process, so they cannot be trusted
    to be well formed.
    """
    try:
        payload = json.loads(message_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise MalformedMessageError from error

    if not isinstance(payload, dict):
        raise MalformedMessageError()

    expected = {field.name for field in fields(EmailJob)}
    received = set(payload)

    missing_fields = expected - received
    if missing_fields:
        raise MalformedMessageError(sorted(missing_fields))

    unexpected_fields = received - expected
    if unexpected_fields:
        raise MalformedMessageError(sorted(unexpected_fields))

    return EmailJob(**payload)





def publish_email_job(channel: Channel, queue_name: str, email_job: EmailJob) -> None:
    """Send one EmailJob to the queue, in a form that survives a broker restart.

    Publishing returns as soon as the message is handed to the client library. It does not
    wait for the broker to confirm it (that is a later topic).
    """
    channel.basic_publish(
        exchange="",
        routing_key=queue_name,
        body=serialize_email_job(email_job),
        properties=pika.BasicProperties(delivery_mode=pika.DeliveryMode.Persistent)
    )



def consume_next_email_job(channel: Channel, queue_name: str) -> EmailJob | None:
    """Take the oldest job off the queue, or return None if the queue is empty.

    Do not wait for a job to arrive. For this milestone, tell the broker the message is
    handled as soon as you receive it (automatic acknowledgement). You will revisit that
    decision in Milestone 3.
    """
    method_frame, header_frame, body = channel.basic_get(
        queue=queue_name,
        auto_ack=True,
    )

    if method_frame is None:
        return None

    return deserialize_email_job(body)
