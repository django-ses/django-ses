"""
Opt-in tests that send through Amazon SES itself, with API v1 and v2, and read
each message back from a testmail.app inbox as it was received.

They check what SES delivered, not only the request django-ses built, so a change
that SES rejects or that breaks the message (encoding, attachments) shows up.

Setup:
    Skipped unless SES_LIVE_FROM_EMAIL, TESTMAIL_API_KEY and TESTMAIL_NAMESPACE
    are set. AWS credentials come from boto3's usual chain (environment
    variables or a profile). Messages go to
    {TESTMAIL_NAMESPACE}.django-ses@inbox.testmail.app; in the SES sandbox,
    verify that address once.
    Run: python runtests.py

Environment Variables:
    SES_LIVE_FROM_EMAIL: a sender verified in SES
    SES_LIVE_REGION: the SES region (default: us-east-1)
    SES_LIVE_IDENTITY_ARN: the sender's identity ARN, for the ARN tests (optional)
    TESTMAIL_API_KEY, TESTMAIL_NAMESPACE: the testmail.app inbox
"""

from __future__ import annotations

import hashlib
import os
import time
import uuid
from unittest import SkipTest

import requests
from django.core.mail import EmailMessage
from django.test import TestCase, override_settings

SES_LIVE_FROM_EMAIL = os.environ.get("SES_LIVE_FROM_EMAIL")
SES_LIVE_REGION = os.environ.get("SES_LIVE_REGION", "us-east-1")
SES_LIVE_IDENTITY_ARN = os.environ.get("SES_LIVE_IDENTITY_ARN")
TESTMAIL_API_KEY = os.environ.get("TESTMAIL_API_KEY")
TESTMAIL_NAMESPACE = os.environ.get("TESTMAIL_NAMESPACE")
# One fixed tag, so a sandboxed SES account needs a single verified recipient.
TESTMAIL_TAG = "django-ses"


@override_settings(
    EMAIL_BACKEND="django_ses.SESBackend",
    AWS_SES_REGION_NAME=SES_LIVE_REGION,
    AWS_SES_AUTO_THROTTLE=None,  # sending is then the only permission the credentials need
)
class LiveSESTest(TestCase):
    """
    Sends real email through SES. See the module docstring for the settings.
    """

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()

        if not (SES_LIVE_FROM_EMAIL and TESTMAIL_API_KEY and TESTMAIL_NAMESPACE):
            raise SkipTest("SES_LIVE_FROM_EMAIL, TESTMAIL_API_KEY and TESTMAIL_NAMESPACE are not set")

    def _get_received_message(self, subject: str, sent_from: int) -> dict:
        """
        Poll the testmail.app inbox until the message with this subject arrives.

        Args:
            subject: The unique subject of the sent message
            sent_from: Unix time in milliseconds, before the message was sent

        Returns:
            The received message from testmail.app's JSON API
        """
        max_attempts = 30
        sleep_interval = 2  # seconds

        for _ in range(max_attempts):
            response = requests.get(
                "https://api.testmail.app/api/json",
                params={
                    "apikey": TESTMAIL_API_KEY,
                    "namespace": TESTMAIL_NAMESPACE,
                    "tag": TESTMAIL_TAG,
                    "timestamp_from": sent_from,
                },
                timeout=10,
            )
            # The error text, not the URL, which carries the key
            self.assertEqual(response.status_code, 200, response.text)

            for message in response.json()["emails"]:
                if message["subject"] == subject:
                    return message

            time.sleep(sleep_interval)

        self.fail(f"No message with subject {subject!r} after {max_attempts * sleep_interval}s")
        return {}

    def _send_and_verify(self, **ses_settings) -> None:
        """
        Send a message with a unicode subject, body and attachment, and check it as received.

        Args:
            ses_settings: Settings to send with, e.g. USE_SES_V2
        """
        subject = f"Scandinavian Tëst Sübject {uuid.uuid4().hex}"
        from_email = f"Live Test <{SES_LIVE_FROM_EMAIL}>"
        to_email = f"{TESTMAIL_NAMESPACE}.{TESTMAIL_TAG}@inbox.testmail.app"
        body = "Sören & Björn"
        # Binary, so it arrives byte for byte (a text attachment gains a trailing newline)
        attachment = "Attachment Ñame".encode()

        message = EmailMessage(subject, body, from_email, [to_email])
        message.attach("attachment.bin", attachment, "application/octet-stream")

        # A minute early, in case this clock runs ahead of testmail.app's; the subject picks the message
        sent_from = int(time.time() * 1000) - 60_000
        with override_settings(**ses_settings):
            # Verify email was sent (returns 1 for success)
            self.assertEqual(message.send(), 1)

        received = self._get_received_message(subject, sent_from)

        # testmail.app parses addresses into name and address
        self.assertEqual(received["from_parsed"], [{"address": SES_LIVE_FROM_EMAIL, "name": "Live Test"}])
        self.assertEqual(received["to_parsed"], [{"address": to_email, "name": ""}])
        self.assertEqual(received["text"].strip(), body)
        self.assertEqual(len(received["attachments"]), 1)
        self.assertEqual(received["attachments"][0]["filename"], "attachment.bin")
        self.assertEqual(received["attachments"][0]["checksum"], hashlib.md5(attachment).hexdigest())

    def test_send_email_v1(self) -> None:
        """Test sending an email through SES v1 (send_raw_email)."""
        self._send_and_verify(USE_SES_V2=False)

    def test_send_email_v2(self) -> None:
        """Test sending an email through SES v2 (send_email)."""
        self._send_and_verify(USE_SES_V2=True)

    def test_send_email_with_identity_arns_v1(self) -> None:
        """Test that SES v1 accepts the source, from and return-path ARNs."""
        if not SES_LIVE_IDENTITY_ARN:
            self.skipTest("SES_LIVE_IDENTITY_ARN is not set")

        self._send_and_verify(
            USE_SES_V2=False,
            AWS_SES_SOURCE_ARN=SES_LIVE_IDENTITY_ARN,
            AWS_SES_FROM_ARN=SES_LIVE_IDENTITY_ARN,
            AWS_SES_RETURN_PATH_ARN=SES_LIVE_IDENTITY_ARN,
        )

    def test_send_email_with_identity_arns_v2(self) -> None:
        """Test that SES v2 accepts the from and return-path ARNs, with the return path set."""
        if not SES_LIVE_IDENTITY_ARN:
            self.skipTest("SES_LIVE_IDENTITY_ARN is not set")

        self._send_and_verify(
            USE_SES_V2=True,
            AWS_SES_FROM_ARN=SES_LIVE_IDENTITY_ARN,
            AWS_SES_RETURN_PATH=SES_LIVE_FROM_EMAIL,
            AWS_SES_RETURN_PATH_ARN=SES_LIVE_IDENTITY_ARN,
        )
