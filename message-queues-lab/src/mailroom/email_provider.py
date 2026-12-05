"""A fake third-party email API (think SendGrid or Amazon SES).

Real providers are slow (network round trips) and occasionally unavailable. This fake lets
the lab control both, and it records every email it "sends" so tests can check the outcome.
It is safe to call from several threads at once.
"""

import threading
import time
from dataclasses import dataclass


class EmailProviderError(Exception):
    """Base class for every error the email provider can raise."""


class ProviderUnavailableError(EmailProviderError):
    """The provider could not be reached (outage, timeout, rate limit)."""


@dataclass(frozen=True)
class SentEmail:
    recipient: str
    template: str
    order_id: str


class FakeEmailProvider:
    def __init__(self, latency_seconds: float = 0.0) -> None:
        if latency_seconds < 0:
            raise ValueError("latency_seconds cannot be negative")
        self.latency_seconds = latency_seconds
        self._lock = threading.Lock()
        self._is_down = False
        self._failing_recipients: set[str] = set()
        self._sent_emails: list[SentEmail] = []

    def go_down(self) -> None:
        """Simulate a full outage: every send fails until come_back_up() is called."""
        with self._lock:
            self._is_down = True

    def come_back_up(self) -> None:
        with self._lock:
            self._is_down = False

    def fail_for_recipient(self, recipient: str) -> None:
        """Make sends to one address fail, to simulate a single bad job."""
        with self._lock:
            self._failing_recipients.add(recipient)

    def send(self, recipient: str, template: str, order_id: str) -> None:
        # Simulated network round trip. Sleeping outside the lock lets
        # concurrent senders overlap, like real HTTP calls would.
        time.sleep(self.latency_seconds)

        with self._lock:
            if self._is_down:
                raise ProviderUnavailableError("email provider is unavailable")
            if recipient in self._failing_recipients:
                raise ProviderUnavailableError(f"email provider rejected the call for {recipient}")
            self._sent_emails.append(
                SentEmail(recipient=recipient, template=template, order_id=order_id)
            )

    @property
    def sent_emails(self) -> list[SentEmail]:
        """A copy of every successfully sent email, oldest first."""
        with self._lock:
            return list(self._sent_emails)
