import json
import weakref
from unittest import mock

import django
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from django_ses import utils as ses_utils
from django_ses import views as ses_views
from django_ses.inbound import BaseHandler
from django_ses.signals import (
    bounce_received,
    click_received,
    complaint_received,
    delivery_received,
    open_received,
    send_received,
)
from tests.mocks import (
    get_mock_bounce,
    get_mock_click,
    get_mock_complaint,
    get_mock_delivery,
    get_mock_open,
    get_mock_received_sns,
    get_mock_send,
)


def patch_signal_receiver(signal, mock_func):
    """
    Patch a Django signal receiver with a mock function.

    Handles differences in receiver structure across Django versions:
    - Django <5: (lookup_key, weakref)
    - Django 5.x: (lookup_key, weakref, is_async)
    - Django >=6: (lookup_key, weakref, sender_weakref, is_async)

    Args:
        signal: The Django signal to patch
        mock_func: The mock function to use as replacement
    """
    receiver = signal.receivers[0]

    if django.VERSION[0] < 5:
        patched_receiver = (receiver[0], weakref.ref(mock_func))
    elif django.VERSION[0] < 6:
        patched_receiver = (receiver[0], weakref.ref(mock_func), False)
    else:
        patched_receiver = (receiver[0], weakref.ref(mock_func), None, False)

    signal.receivers[0] = patched_receiver


class HandleBounceTestCase(TestCase):
    """
    Test the bounce web hook handler.
    """

    def setUp(self):
        self._old_bounce_receivers = bounce_received.receivers
        bounce_received.receivers = []

        self._old_complaint_receivers = complaint_received.receivers
        complaint_received.receivers = []

    def tearDown(self):
        bounce_received.receivers = self._old_bounce_receivers
        complaint_received.receivers = self._old_complaint_receivers

    def test_handle_bounce_event(self):
        """
        Test handling a normal bounce request.
        """
        req_mail_obj, req_bounce_obj, notification = get_mock_bounce("eventType")

        def _handler(sender, mail_obj, bounce_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_bounce_obj, bounce_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        bounce_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True

            response = self.client.post(
                reverse("django_ses_bounce"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    def test_handle_bounce_notification(self):
        """
        Test handling a normal bounce request.
        """
        req_mail_obj, req_bounce_obj, notification = get_mock_bounce("notificationType")

        def _handler(sender, mail_obj, bounce_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_bounce_obj, bounce_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        bounce_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True

            response = self.client.post(
                reverse("django_ses_bounce"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    @override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=["arn:aws:sns:us-east-1:123456789012:SomeOtherTopic"])
    def test_handle_bounce_rejects_untrusted_topic(self):
        """The deprecated bounce webhook also enforces the topic allowlist."""
        _, _, notification = get_mock_bounce("eventType")

        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("django_ses_bounce"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, "Untrusted topic.".encode())


# We're using a TransactionTestCase instead of a TestCase because we want to
# avoid using transactions. Calls to atomic() will disconnect the signal
# handlers, which is exactly what we're trying to test here.
class HandleBounceTestCaseWithBL(TransactionTestCase):
    @override_settings(AWS_SES_VERIFY_BOUNCE_SIGNATURES=False)
    def test_bounce_event_can_perform_blacklist(self):
        """
        Test if bounce events result in blacklisted emails (if the feature has
        been enabled)
        """

        mail_obj, bounce_obj, notification = get_mock_bounce("eventType")

        # We can't use mock.patch("django_ses.signals.bounce_handler") here
        # because the signal gets registered way before this code is executed.
        # We would be late even if we tried to patch it in the setUp() method.
        # The only way is to patch the actual .receivers prop at "this" exact
        # moment.
        mock_func = mock.MagicMock()
        patch_signal_receiver(bounce_received, mock_func)
        response = self.client.post(
            reverse("django_ses_bounce"), json.dumps(notification), content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(mock_func.call_count, 1)

    @override_settings(AWS_SES_VERIFY_BOUNCE_SIGNATURES=False)
    def test_complaint_event_can_perform_blacklist(self):
        """
        Test if complaint events result in blacklisted emails (if the feature
        has been enabled)
        """

        mail_obj, complaint_obj, notification = get_mock_complaint("eventType")

        # We can't use mock.patch("django_ses.signals.complaint_handler") here
        # because the signal gets registered way before this code is executed.
        # We would be late even if we tried to patch it in the setUp() method.
        # The only way is to patch the actual .receivers prop at "this" exact
        # moment.
        mock_func = mock.MagicMock()
        patch_signal_receiver(complaint_received, mock_func)

        response = self.client.post(
            reverse("django_ses_bounce"), json.dumps(notification), content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(mock_func.call_count, 1)


class HandleEventTestCase(TestCase):
    """
    Test the event web hook handler.
    """

    def setUp(self):
        self._old_bounce_receivers = bounce_received.receivers
        bounce_received.receivers = []

        self._old_complaint_receivers = complaint_received.receivers
        complaint_received.receivers = []

    def tearDown(self):
        bounce_received.receivers = self._old_bounce_receivers
        complaint_received.receivers = self._old_complaint_receivers

    def test_handle_bounce_event(self):
        """
        Test handling a normal bounce request.
        """
        req_mail_obj, req_bounce_obj, notification = get_mock_bounce("eventType")

        def _handler(sender, mail_obj, bounce_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_bounce_obj, bounce_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        bounce_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    def test_handle_bounce_notification(self):
        """
        Test handling a normal bounce request.
        """
        req_mail_obj, req_bounce_obj, notification = get_mock_bounce("notificationType")

        def _handler(sender, mail_obj, bounce_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_bounce_obj, bounce_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        bounce_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    def test_handle_send_event(self):
        """
        Test handling a send event request.
        """
        req_mail_obj, req_send_obj, notification = get_mock_send()

        def _handler(sender, mail_obj, send_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_send_obj, send_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        send_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    def test_handle_delivery_event(self):
        """
        Test handling a delivery event request.
        """
        req_mail_obj, req_delivery_obj, notification = get_mock_delivery()

        def _handler(sender, mail_obj, delivery_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_delivery_obj, delivery_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        delivery_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    def test_handle_open_event(self):
        """
        Test handling a open event request.
        """
        req_mail_obj, req_open_obj, notification = get_mock_open()

        def _handler(sender, mail_obj, open_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_open_obj, open_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        open_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    def test_handle_click_event(self):
        """
        Test handling a click event request.
        """
        req_mail_obj, req_click_obj, notification = get_mock_click()

        def _handler(sender, mail_obj, click_obj, raw_message, **kwargs):
            _handler.call_count += 1
            self.assertEqual(req_mail_obj, mail_obj)
            self.assertEqual(req_click_obj, click_obj)
            self.assertEqual(raw_message, json.dumps(notification).encode())

        _handler.call_count = 0
        click_received.connect(_handler)

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(_handler.call_count, 1)

    @override_settings(AWS_SES_INBOUND_HANDLER="global.DummyClass")
    def test_handle_received_event(self):
        """
        Test handling a received event request.
        """

        req_mail_obj, req_content, req_receipt_obj, notification = get_mock_received_sns()

        class DummyClass(BaseHandler):
            def process(self):
                pass

            def handle(self):
                pass

        with mock.patch("importlib.import_module") as mock_import_module:
            mock_import_module.return_value = mock.MagicMock(DummyClass=DummyClass)

            with mock.patch.object(DummyClass, "handle") as mock_handle:
                # Mock the verification
                with mock.patch.object(ses_utils, "verify_event_message") as verify:
                    verify.return_value = True
                    response = self.client.post(
                        reverse("event_webhook"), json.dumps(notification), content_type="application/json"
                    )
                self.assertEqual(response.status_code, 200)

                mock_handle.assert_called_once()

    def test_handle_received_event_without_handler(self):
        """
        Without AWS_SES_INBOUND_HANDLER, received emails are ignored with a warning, logged once per process.
        """
        _, _, _, notification = get_mock_received_sns()
        ses_views._warn_inbound_handler_not_set.cache_clear()
        self.addCleanup(ses_views._warn_inbound_handler_not_set.cache_clear)

        with mock.patch("importlib.import_module") as mock_import_module:
            with mock.patch.object(ses_utils, "verify_event_message") as verify:
                verify.return_value = True
                with self.assertLogs("django_ses.views", level="WARNING") as logs:
                    for _ in range(2):
                        response = self.client.post(
                            reverse("event_webhook"), json.dumps(notification), content_type="application/json"
                        )
                        self.assertEqual(response.status_code, 200)

        mock_import_module.assert_not_called()
        self.assertEqual(
            logs.output,
            ["WARNING:django_ses.views:Received an inbound email, but AWS_SES_INBOUND_HANDLER isn't set. Ignoring it."],
        )

    def test_handle_received_event_with_invalid_handler_path(self):
        """
        A received email is ignored with an error when AWS_SES_INBOUND_HANDLER can't be imported.
        """
        _, _, _, notification = get_mock_received_sns()

        # No dot, so there's no module to import from; then a module that doesn't exist.
        for handler in ["MyReceiver", "nonexistent_module.MyReceiver"]:
            with self.subTest(handler=handler), override_settings(AWS_SES_INBOUND_HANDLER=handler):
                with mock.patch.object(ses_utils, "verify_event_message") as verify:
                    verify.return_value = True
                    with self.assertLogs("django_ses.views", level="ERROR") as logs:
                        response = self.client.post(
                            reverse("event_webhook"), json.dumps(notification), content_type="application/json"
                        )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [record.getMessage() for record in logs.records],
                    [f"Could not import AWS_SES_INBOUND_HANDLER {handler!r}. Ignoring the received email."],
                )

    @override_settings(AWS_SES_INBOUND_HANDLER="my_app.MyReceiver")
    def test_handle_received_event_with_handler_import_error(self):
        """
        A received email is ignored with an error when importing the handler's module raises ImportError.
        """
        _, _, _, notification = get_mock_received_sns()

        with mock.patch("importlib.import_module", side_effect=ImportError("cannot import name 'x' from 'y'")):
            with mock.patch.object(ses_utils, "verify_event_message") as verify:
                verify.return_value = True
                with self.assertLogs("django_ses.views", level="ERROR") as logs:
                    response = self.client.post(
                        reverse("event_webhook"), json.dumps(notification), content_type="application/json"
                    )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [record.getMessage() for record in logs.records],
            ["Could not import AWS_SES_INBOUND_HANDLER 'my_app.MyReceiver'. Ignoring the received email."],
        )

    def test_bad_json(self):
        """
        Test request with invalid JSON.
        """
        response = self.client.post(reverse("event_webhook"), "This is not JSON", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, "The request body could not be deserialized. Bad JSON.".encode())

    def test_bad_signature(self):
        """
        Test handling a click event request.
        """
        req_mail_obj, req_click_obj, notification = get_mock_click()

        # Mock the verification
        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = False
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, "Signature verification failed.".encode())

    @override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=["arn:aws:sns:us-east-1:123456789012:MyTopic"])
    def test_trusted_topic_is_processed(self):
        """
        A notification from an allowlisted topic is processed as before.
        """
        _, _, notification = get_mock_click()

        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)

    @override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=["arn:aws:sns:us-east-1:123456789012:SomeOtherTopic"])
    def test_untrusted_topic_is_rejected(self):
        """
        A validly signed notification from a topic that isn't allowlisted must
        still be rejected: a valid signature only proves AWS sent it, not that
        it came from a topic this application owns or subscribed to.
        """
        _, _, notification = get_mock_click()

        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, "Untrusted topic.".encode())

    def test_no_allowlist_preserves_existing_behaviour(self):
        """
        With AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS unset (the default), any topic
        is still accepted, matching behaviour prior to this check existing.
        """
        _, _, notification = get_mock_click()

        with mock.patch.object(ses_utils, "verify_event_message") as verify:
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)

    @override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=["arn:aws:sns:us-east-1:123456789012:MyTopic"])
    def test_untrusted_subscription_confirmation_is_not_confirmed(self):
        """
        A SubscriptionConfirmation for an untrusted topic must be rejected
        before django-ses ever fetches the SubscribeURL, since visiting that
        URL is what actually attaches the attacker's topic to this endpoint.
        """
        notification = {
            "Type": "SubscriptionConfirmation",
            "MessageId": "165545c9-2a5c-472c-8df2-7ff2be2b3b1b",
            "TopicArn": "arn:aws:sns:us-east-1:123456789012:AttackerTopic",
            "SubscribeURL": "https://sns.us-east-1.amazonaws.com/?Action=ConfirmSubscription&...",
            "Timestamp": "2012-05-02T00:54:06.655Z",
            "SignatureVersion": "1",
            "Signature": "",
            "SigningCertURL": "",
        }

        with (
            mock.patch.object(ses_utils, "verify_event_message") as verify,
            mock.patch("django_ses.utils.sns.urlopen") as urlopen,
        ):
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 400)
        urlopen.assert_not_called()

    @override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=["arn:aws:sns:us-east-1:123456789012:MyTopic"])
    def test_trusted_subscription_confirmation_is_confirmed(self):
        """A SubscriptionConfirmation for an allowlisted topic still confirms."""
        notification = {
            "Type": "SubscriptionConfirmation",
            "MessageId": "165545c9-2a5c-472c-8df2-7ff2be2b3b1b",
            "TopicArn": "arn:aws:sns:us-east-1:123456789012:MyTopic",
            "SubscribeURL": "https://sns.us-east-1.amazonaws.com/?Action=ConfirmSubscription&Token=abc",
            "Timestamp": "2012-05-02T00:54:06.655Z",
            "SignatureVersion": "1",
            "Signature": "",
            "SigningCertURL": "",
        }

        with (
            mock.patch.object(ses_utils, "verify_event_message") as verify,
            mock.patch("django_ses.utils.sns.urlopen") as urlopen,
        ):
            verify.return_value = True
            urlopen.return_value.read.return_value = b"ok"
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        urlopen.assert_called_once()

    @override_settings(AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS=["arn:aws:sns:us-east-1:123456789012:MyTopic"])
    def test_untrusted_subscribe_url_is_not_fetched(self):
        """SubscribeURL must be an https SNS host even for a trusted topic."""
        notification = {
            "Type": "SubscriptionConfirmation",
            "MessageId": "165545c9-2a5c-472c-8df2-7ff2be2b3b1b",
            "TopicArn": "arn:aws:sns:us-east-1:123456789012:MyTopic",
            "SubscribeURL": "file:///etc/passwd",
            "Timestamp": "2012-05-02T00:54:06.655Z",
            "SignatureVersion": "1",
            "Signature": "",
            "SigningCertURL": "",
        }

        with (
            mock.patch.object(ses_utils, "verify_event_message") as verify,
            mock.patch("django_ses.utils.sns.urlopen") as urlopen,
        ):
            verify.return_value = True
            response = self.client.post(
                reverse("event_webhook"), json.dumps(notification), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200)
        urlopen.assert_not_called()
