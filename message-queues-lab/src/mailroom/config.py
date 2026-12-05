import os
from dataclasses import dataclass

# Local-only development credentials; they match docker-compose.yml.
DEFAULT_RABBITMQ_URL = "amqp://mailroom:mailroom@localhost:5672/%2F"
DEFAULT_RABBITMQ_MANAGEMENT_URL = "http://localhost:15672"


@dataclass(frozen=True)
class RabbitMQSettings:
    # AMQP is the protocol producers and consumers speak to the broker.
    amqp_url: str
    # The management HTTP API powers the web UI; tests also use it to inspect queues.
    management_url: str


def get_rabbitmq_settings() -> RabbitMQSettings:
    return RabbitMQSettings(
        amqp_url=os.environ.get("RABBITMQ_URL", DEFAULT_RABBITMQ_URL),
        management_url=os.environ.get("RABBITMQ_MANAGEMENT_URL", DEFAULT_RABBITMQ_MANAGEMENT_URL),
    )
