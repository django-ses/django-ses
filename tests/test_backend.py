# -*- coding: utf-8 -*-

import email
import unittest
import warnings
from unittest import mock

import django
from botocore.exceptions import ClientError
from django.core.mail import EmailMessage, send_mail
from django.test import TestCase, override_settings
from django.utils.encoding import smart_str

import django_ses
from django_ses import models
from tests.helper import decode_email_header

# random key generated with `openssl genrsa 512`
DKIM_PRIVATE_KEY = """
-----BEGIN RSA PRIVATE KEY-----
MIIBOwIBAAJBALCKsjD8UUxBESo1OLN6gptp1lD0U85AgXGL571/SQ3k61KhAQ8h
hL3lnfQKn/XCl2oCXscEwgJv43IUs+VETWECAwEAAQJAQ8XK6GFEuHhWJZTu4n/K
ee0keEmDjq9WwgdKfIXLvsgaaNxCObhzv7G5rPU+U/3z1/0CtGR+DOPgoiaI/5HM
XQIhAN4h+o2WzRrz+dD/+zMGC9h1KEFvukIoP62kLOxW0eg/AiEAy3VD+UkRni4H
6UEJgCe0oZIiBCxj12/wUHFj1cfJYl8CICsndsGjFl2yIEpWMLsM5ag7uoJb7leD
8jsNthyEEWuJAiEAjeF6w26HEK286pZmD66gskN74TkrbuMqzI4mNsCZ2TUCIQCJ
HuuR7wc0HJ/cfVi8Kgm5B+sHY9/7KDWAYGGnbGgCNA==
-----END RSA PRIVATE KEY-----
"""
DKIM_PUBLIC_KEY = (
    "MFwwDQYJKoZIhvcNAQEBBQADSwAwSAJBALCKsjD8UUxBESo1OLN6gptp1lD0U85AgXGL571/SQ3k61KhAQ8hhL3lnfQKn/"
    "XCl2oCXscEwgJv43IUs+VETWECAwEAAQ=="
)


class SESConfigurationSetTester(object):
    def __init__(self, configuration_set):
        self.message = None
        self.dkim_domain = None
        self.dkim_key = None
        self.dkim_selector = None
        self.dkim_headers = ()
        self.configuration_set = configuration_set

    def __call__(self, message, dkim_domain=None, dkim_key=None, dkim_selector=None, dkim_headers=()):
        self.message = message
        self.dkim_domain = dkim_domain
        self.dkim_key = dkim_key
        self.dkim_selector = dkim_selector
        self.dkim_headers = dkim_headers
        return self.configuration_set


class SESTenantTester(object):
    def __init__(self, tenant):
        self.message = None
        self.dkim_domain = None
        self.dkim_key = None
        self.dkim_selector = None
        self.dkim_headers = ()
        self.tenant = tenant

    def __call__(self, message, dkim_domain=None, dkim_key=None, dkim_selector=None, dkim_headers=()):
        self.message = message
        self.dkim_domain = dkim_domain
        self.dkim_key = dkim_key
        self.dkim_selector = dkim_selector
        self.dkim_headers = dkim_headers
        return self.tenant


class FakeSESConnection:
    """
    A fake SES connection for testing purposes.It behaves similarly
    to django's dummy backend
    (https://docs.djangoproject.com/en/dev/topics/email/#dummy-backend)

    Emails sent with send_raw_email is stored in ``outbox`` attribute
    which is a list of kwargs received by ``send_raw_email``.
    """

    outbox = []

    """Override `SESConnection.__init__ to skip session creation."""

    def __init__(self, *args, **kwargs):
        pass

    def send_raw_email(self, **kwargs):
        self.outbox.append(kwargs)
        return {
            "MessageId": "fake_message_id",
            "ResponseMetadata": {
                "RequestId": "fake_request_id",
            },
        }

    def send_email(self, **kwargs):
        self.outbox.append(kwargs)
        return {
            "MessageId": "fake_message_id",
            "ResponseMetadata": {
                "RequestId": "fake_request_id",
            },
        }

    @classmethod
    def client(cls, *args, **kwargs):
        return cls(args, kwargs)


class FakeSESBackend(django_ses.SESBackend):
    """
    A fake SES backend for testing purposes. It overrides the real SESBackend's
    get_rate_limit method so we can run tests without valid AWS credentials.
    """

    def get_rate_limit(self):
        return 10

    def create_session(self) -> FakeSESConnection:
        return FakeSESConnection


class ClientErrorSESConnection(FakeSESConnection):
    """Raises the ClientError boto3 raises when SES rejects a send."""

    def send_raw_email(self, **kwargs):
        raise ClientError(
            {
                "Error": {
                    "Code": "MessageRejected",
                    "Message": "Email address is not verified.",
                }
            },
            "SendRawEmail",
        )

    def send_email(self, **kwargs):
        raise ClientError(
            {
                "Error": {
                    "Code": "MessageRejected",
                    "Message": "Email address is not verified.",
                }
            },
            "SendEmail",
        )


class ClientErrorSESBackend(FakeSESBackend):
    def create_session(self):
        return ClientErrorSESConnection


@override_settings(EMAIL_BACKEND="tests.test_backend.FakeSESBackend")
class SESBackendTest(TestCase):
    def setUp(self):
        self.outbox = FakeSESConnection.outbox

    def tearDown(self):
        # Empty outbox every time test finishes
        FakeSESConnection.outbox = []

    @override_settings(AWS_SES_CONFIGURATION_SET=None)
    def test_send_mail(self):
        from_addr = "Albertus Magnus <albertus.magnus@example.com>"

        send_mail("subject", "body\n", from_addr, ["to@example.com"])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["RawMessage"]["Data"]))
        self.assertTrue("X-SES-CONFIGURATION-SET" not in mail.keys())
        self.assertEqual(mail["subject"], "subject")
        self.assertEqual(decode_email_header(mail["from"]), from_addr)
        self.assertEqual(mail["to"], "to@example.com")
        self.assertEqual(mail.get_payload(), "body\r\n")

    @override_settings(AWS_SES_USE_BLACKLIST=True)
    def test_send_mail_when_blacklisted(self):
        len_queue = len(self.outbox)
        send_mail("Hello", "world", "foo@bar.com", ["xyz@bar.com"])
        # It should have sent the email because 'xyz@bar.com' is not blacklisted
        self.assertEqual(len_queue + 1, len(self.outbox))

        models.BlacklistedEmail.objects.create(email="xyz@bar.com")

        len_queue = len(self.outbox)
        send_mail("Hello", "world", "foo@bar.com", ["xyz@bar.com"])
        # It shouldn't have sent the email because 'xyz@bar.com' is blacklisted
        self.assertEqual(len_queue, len(self.outbox))

        len_queue = len(self.outbox)

        with override_settings(AWS_SES_USE_BLACKLIST=False):
            send_mail("Hello", "world", "foo@bar.com", ["xyz@bar.com"])

        # It should have sent the email because even if 'xyz@bar.com' is
        # blacklisted, AWS_SES_USE_BLACKLIST is set to False
        self.assertEqual(len_queue + 1, len(self.outbox))

    @override_settings(AWS_SES_USE_BLACKLIST=True)
    def test_send_mail_to_cc_bcc_when_blacklisted(self):
        models.BlacklistedEmail.objects.create(email="foo1@bar.com")
        models.BlacklistedEmail.objects.create(email="foo2@bar.com")

        len_queue = len(self.outbox)
        email = EmailMessage(
            subject="Hello",
            body="world",
            from_email="from@email.com",
            to=["foo@bar.com"],
            bcc=["foo1@bar.com", "foo3@bar.com"],
            cc=["foo2@bar.com", "foo4@bar.com"],
        )
        email.send()

        self.assertEqual(len_queue + 1, len(self.outbox))
        destinations = self.outbox[0].get("Destinations")
        self.assertEqual(len(destinations), 3)
        self.assertIn("foo@bar.com", destinations)
        self.assertIn("foo3@bar.com", destinations)
        self.assertIn("foo4@bar.com", destinations)

    @override_settings(AWS_SES_USE_BLACKLIST=True, AWS_SES_CONFIGURATION_SET=None)
    def test_send_mail_keeps_display_name_when_not_blacklisted(self):
        recipient = "Ann Example <Ann@Example.com>"
        blocked = "Blocked Person <Blocked@Example.com>"
        models.BlacklistedEmail.objects.create(email="blocked@example.com")

        send_mail("subject", "body\n", "from@example.com", [recipient])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["RawMessage"]["Data"]))
        self.assertEqual(mail["to"], recipient)
        self.assertEqual(message["Destinations"], [recipient])

        send_mail("subject", "body\n", "from@example.com", [recipient, blocked])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["RawMessage"]["Data"]))
        self.assertEqual(mail["to"], recipient)
        self.assertEqual(message["Destinations"], [recipient])

    @override_settings(AWS_SES_CONFIGURATION_SET=None)
    def test_send_mail_unicode_body(self):
        unicode_from_addr = "Unicode Name óóóóóó <from@example.com>"

        send_mail("Scandinavian", "Sören & Björn\n", unicode_from_addr, ["to@example.com"])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["RawMessage"]["Data"]))
        self.assertTrue("X-SES-CONFIGURATION-SET" not in mail.keys())
        self.assertEqual(mail["subject"], "Scandinavian")
        self.assertEqual(decode_email_header(mail["from"]), unicode_from_addr)
        self.assertEqual(mail["to"], "to@example.com")
        self.assertEqual(mail.get_payload(), "Sören & Björn\r\n")

    @override_settings(AWS_SES_CONFIGURATION_SET="test-set")
    def test_configuration_set_send_mail(self):
        send_mail("subject", "body\n", "from@example.com", ["to@example.com"])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["RawMessage"]["Data"]))
        self.assertEqual(mail["X-SES-CONFIGURATION-SET"], "test-set")
        self.assertEqual(mail["subject"], "subject")
        self.assertEqual(mail["from"], "from@example.com")
        self.assertEqual(mail["to"], "to@example.com")
        self.assertEqual(mail.get_payload(), "body\r\n")

    def test_configuration_set_callable_send_mail(self):
        config_set_callable = SESConfigurationSetTester("my-config-set")

        with override_settings(AWS_SES_CONFIGURATION_SET=config_set_callable):
            send_mail("subject", "body\n", "from@example.com", ["to@example.com"])

        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["RawMessage"]["Data"]))
        # ensure we got the correct configuration message payload
        self.assertEqual(mail["X-SES-CONFIGURATION-SET"], "my-config-set")
        self.assertEqual(mail["subject"], "subject")
        self.assertEqual(mail["from"], "from@example.com")
        self.assertEqual(mail["to"], "to@example.com")
        self.assertEqual(mail.get_payload(), "body\r\n")
        # ensure we passed in the proper arguments to our callable
        self.assertEqual(config_set_callable.message.subject, "subject")
        self.assertEqual(config_set_callable.dkim_domain, None)
        self.assertEqual(config_set_callable.dkim_key, None)
        self.assertEqual(config_set_callable.dkim_selector, "ses")
        self.assertEqual(config_set_callable.dkim_headers, ["From", "To", "Cc", "Subject"])


@override_settings(
    EMAIL_BACKEND="tests.test_backend.FakeSESBackend",
    USE_SES_V2=True,
    AWS_SES_FROM_ARN=None,
    AWS_SES_SOURCE_ARN=None,
)
class SESV2BackendTest(TestCase):
    def setUp(self):
        self.outbox = FakeSESConnection.outbox
        patcher = mock.patch("django_ses._botocore_version", return_value=(1, 40, 0))
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        # Empty outbox every time test finishes
        FakeSESConnection.outbox = []

    def _rfc2047_helper(self, value_to_encode):
        # references: https://docs.python.org/3/library/email.header.html, https://tools.ietf.org/html/rfc2047.html
        name, addr = email.utils.parseaddr(value_to_encode)
        name = email.header.Header(name).encode()
        return email.utils.formataddr((name, addr))

    def test_rfc2047_helper(self):
        # Ensures that the underlying email.header library code is encoding as expected, using known values
        unicode_from_addr = "Unicode Name óóóóóó <from@example.com>"
        rfc2047_encoded_from_addr = "=?utf-8?b?VW5pY29kZSBOYW1lIMOzw7PDs8Ozw7PDsw==?= <from@example.com>"
        self.assertEqual(self._rfc2047_helper(unicode_from_addr), rfc2047_encoded_from_addr)

    @override_settings(AWS_SES_CONFIGURATION_SET=None)
    def test_send_mail(self):
        unicode_from_addr = "Unicode Name óóóóóó <from@example.com>"

        send_mail("subject", "body\n", unicode_from_addr, ["to@example.com"])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["Content"]["Raw"]["Data"]))
        self.assertTrue("X-SES-CONFIGURATION-SET" not in mail.keys())
        self.assertEqual(mail["subject"], "subject")
        self.assertEqual(decode_email_header(mail["from"]), unicode_from_addr)
        self.assertEqual(mail["to"], "to@example.com")
        self.assertEqual(mail.get_payload(), "body\r\n")

    @override_settings(AWS_SES_CONFIGURATION_SET="test-set")
    def test_configuration_set_send_mail(self):
        send_mail("subject", "body\n", "from@example.com", ["to@example.com"])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["Content"]["Raw"]["Data"]))
        self.assertEqual(mail["X-SES-CONFIGURATION-SET"], "test-set")
        self.assertEqual(mail["subject"], "subject")
        self.assertEqual(mail["from"], "from@example.com")
        self.assertEqual(mail["to"], "to@example.com")
        self.assertEqual(mail.get_payload(), "body\r\n")

    def test_configuration_set_callable_send_mail(self):
        config_set_callable = SESConfigurationSetTester("my-config-set")
        with override_settings(AWS_SES_CONFIGURATION_SET=config_set_callable):
            send_mail("subject", "body\n", "from@example.com", ["to@example.com"])
        message = self.outbox.pop()
        mail = email.message_from_string(smart_str(message["Content"]["Raw"]["Data"]))
        # ensure we got the correct configuration message payload
        self.assertEqual(mail["X-SES-CONFIGURATION-SET"], "my-config-set")
        self.assertEqual(mail["subject"], "subject")
        self.assertEqual(mail["from"], "from@example.com")
        self.assertEqual(mail["to"], "to@example.com")
        self.assertEqual(mail.get_payload(), "body\r\n")
        # ensure we passed in the proper arguments to our callable
        self.assertEqual(config_set_callable.message.subject, "subject")
        self.assertEqual(config_set_callable.dkim_domain, None)
        self.assertEqual(config_set_callable.dkim_key, None)
        self.assertEqual(config_set_callable.dkim_selector, "ses")
        self.assertEqual(config_set_callable.dkim_headers, ["From", "To", "Cc", "Subject"])

    @override_settings(AWS_SES_TENANT="test-tenant")
    def test_tenant_send_mail(self):
        send_mail("subject", "body\n", "from@example.com", ["to@example.com"])
        self.assertEqual(self.outbox.pop()["TenantName"], "test-tenant")

    def test_tenant_callable_send_mail(self):
        tenant_callable = SESTenantTester("message-tenant")
        with override_settings(AWS_SES_TENANT=tenant_callable):
            send_mail("subject", "body\n", "from@example.com", ["to@example.com"])

        self.assertEqual(self.outbox.pop()["TenantName"], "message-tenant")
        self.assertEqual(tenant_callable.message.subject, "subject")
        self.assertEqual(tenant_callable.dkim_domain, None)
        self.assertEqual(tenant_callable.dkim_key, None)
        self.assertEqual(tenant_callable.dkim_selector, "ses")
        self.assertEqual(tenant_callable.dkim_headers, ["From", "To", "Cc", "Subject"])

    def test_tenant_is_not_set_by_default(self):
        send_mail("subject", "body\n", "from@example.com", ["to@example.com"])
        self.assertNotIn("TenantName", self.outbox.pop())

    def test_tenant_callable_returning_falsy_omits_tenant_name(self):
        for value in (None, ""):
            with self.subTest(value=value), override_settings(AWS_SES_TENANT=SESTenantTester(value)):
                send_mail("subject", "body\n", "from@example.com", ["to@example.com"])
                self.assertNotIn("TenantName", self.outbox.pop())

    def test_tenant_header_sets_tenant_name(self):
        message = EmailMessage(
            "subject", "body", "from@example.com", ["to@example.com"], headers={"X-SES-TENANT": "header-tenant"}
        )
        message.send()
        sent = self.outbox.pop()
        self.assertEqual(sent["TenantName"], "header-tenant")
        mail = email.message_from_string(smart_str(sent["Content"]["Raw"]["Data"]))
        self.assertEqual(mail["X-SES-TENANT"], "header-tenant")

    def test_tenant_header_overrides_setting(self):
        for setting in ("setting-tenant", SESTenantTester("callable-tenant")):
            with self.subTest(setting=setting), override_settings(AWS_SES_TENANT=setting):
                EmailMessage(
                    "subject", "body", "from@example.com", ["to@example.com"], headers={"X-SES-TENANT": "header-tenant"}
                ).send()
                self.assertEqual(self.outbox.pop()["TenantName"], "header-tenant")
                if callable(setting):
                    self.assertIsNone(setting.message)

    def test_tenant_header_without_botocore_support_is_left_in_message(self):
        with mock.patch("django_ses._botocore_version", return_value=(1, 39, 0)):
            EmailMessage(
                "subject", "body", "from@example.com", ["to@example.com"], headers={"X-SES-TENANT": "header-tenant"}
            ).send()
        sent = self.outbox.pop()
        self.assertNotIn("TenantName", sent)
        mail = email.message_from_string(smart_str(sent["Content"]["Raw"]["Data"]))
        self.assertEqual(mail["X-SES-TENANT"], "header-tenant")

    @override_settings(AWS_SES_CONFIGURATION_SET=None, DKIM_DOMAIN="example.com", DKIM_PRIVATE_KEY=DKIM_PRIVATE_KEY)
    def test_dkim_mail(self):
        # DKIM verification uses DNS to retrieve the public key when checking
        # the signature, so we need to replace the standard query response with
        # one that always returns the test key.
        try:
            import dkim
            import dns
        except ImportError:
            return

        def dns_query(qname, rdtype):
            name = dns.name.from_text(qname)
            response = dns.message.from_text('id 1\n;ANSWER\n%s 60 IN TXT "v=DKIM1; p=%s"' % (qname, DKIM_PUBLIC_KEY))
            return dns.resolver.Answer(name, rdtype, 1, response)

        dns.resolver.query = dns_query

        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        message = self.outbox.pop()["RawMessage"]
        self.assertTrue(dkim.verify(message))
        self.assertFalse(dkim.verify(message + "some additional text"))
        self.assertFalse(dkim.verify(message.replace("from@example.com", "from@spam.com")))

    @override_settings(AWS_SES_RETURN_PATH=None, AWS_SES_FROM_EMAIL="from@example.com")
    def test_return_path(self):
        """Ensure that the 'Source' argument sent into send_raw_email uses FromEmailAddress."""
        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        self.assertEqual(self.outbox.pop()["FromEmailAddress"], "from@example.com")

    @override_settings(AWS_SES_RETURN_PATH="reply@example.com")
    def test_feedback_forwarding(self):
        """
        Ensure that the notification address argument uses FeedbackForwardingEmailAddress.
        """
        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        self.assertEqual(self.outbox.pop()["FeedbackForwardingEmailAddress"], "reply@example.com")

    def test_source_arn_is_not_set(self):
        """
        Ensure that the helpers for Identity Owner for SES Sending Authorization are not present, if nothing has been
        configured.
        """
        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        mail = self.outbox.pop()
        self.assertNotIn("FromEmailAddressIdentityArn", mail)
        self.assertNotIn("FeedbackForwardingEmailAddressIdentityArn", mail)

    @override_settings(AWS_SES_SOURCE_ARN="arn:aws:ses:eu-central-1:111111111111:identity/example.com")
    def test_source_arn_is_set(self):
        """
        Ensure that the helpers for Identity Owner for SES Sending Authorization are set correctly.
        """
        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        mail = self.outbox.pop()
        self.assertEqual(
            mail["FromEmailAddressIdentityArn"], "arn:aws:ses:eu-central-1:111111111111:identity/example.com"
        )

    @override_settings(AWS_SES_RETURN_PATH_ARN="arn:aws:ses:eu-central-1:333333333333:identity/example.com")
    def test_return_path_arn_is_set(self):
        """
        Ensure that the return path helper for SES Sending Authorization is sent as
        FeedbackForwardingEmailAddressIdentityArn.
        """
        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        mail = self.outbox.pop()
        self.assertEqual(
            mail["FeedbackForwardingEmailAddressIdentityArn"],
            "arn:aws:ses:eu-central-1:333333333333:identity/example.com",
        )

    @override_settings(
        AWS_SES_SOURCE_ARN="arn:aws:ses:eu-central-1:111111111111:identity/example.com",
        AWS_SES_FROM_ARN="arn:aws:ses:eu-central-1:222222222222:identity/example.com",
        AWS_SES_RETURN_PATH_ARN="arn:aws:ses:eu-central-1:333333333333:identity/example.com",
    )
    def test_from_arn_takes_precedence_when_source_arn_is_set(self):
        """
        Ensure that the helpers for Identity Owner for SES Sending Authorization are set correctly.
        """
        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        mail = self.outbox.pop()
        self.assertEqual(
            mail["FromEmailAddressIdentityArn"], "arn:aws:ses:eu-central-1:222222222222:identity/example.com"
        )


class SESBackendTestInitialize(TestCase):
    def test_auto_throttle(self):
        """
        Ensure that SESBackend handles aws_auto_throttle correctly
        """
        from django_ses import _MISSING
        for throttle_param, throttle_setting, expected_throttle_val in (
            # If provided, we should cast parameter to float
            (1.0, 2.0, 1.0),
            ("1.0", 2.0, 1.0),
            # If 0 or None, we should disable throttling
            (0, 2.0, None),
            (0.0, 2.0, None), 
            (None, 2.0, None),
            # If not provided, we should fall back to the value in Django settings,
            # casting that value to a float
            (_MISSING, 2.0, 2.0),
            (_MISSING, "1.0", 1.0),
            (_MISSING, None, None),
        ):
            with override_settings(AWS_SES_AUTO_THROTTLE=throttle_setting):
                backend = django_ses.SESBackend(aws_auto_throttle=throttle_param)
                self.assertEqual(backend._throttle, expected_throttle_val)

    @override_settings(AWS_SES_TENANT="test-tenant", USE_SES_V2=False)
    def test_tenant_requires_ses_v2(self):
        with self.assertRaisesMessage(ValueError, "AWS_SES_TENANT requires USE_SES_V2=True"):
            django_ses.SESBackend()

    def test_tenant_callable_requires_ses_v2(self):
        with override_settings(AWS_SES_TENANT=SESTenantTester("test-tenant"), USE_SES_V2=False):
            with self.assertRaisesMessage(ValueError, "AWS_SES_TENANT requires USE_SES_V2=True"):
                django_ses.SESBackend()

    @override_settings(USE_SES_V2=True)
    def test_tenant_requires_botocore_1_40(self):
        for tenant in ("test-tenant", SESTenantTester("test-tenant")):
            with self.subTest(tenant=tenant), override_settings(AWS_SES_TENANT=tenant):
                with mock.patch("django_ses._botocore_version", return_value=(1, 39, 9)):
                    with self.assertRaisesMessage(ValueError, "botocore 1.40.0 or newer"):
                        django_ses.SESBackend()

    @override_settings(AWS_SES_TENANT="test-tenant", USE_SES_V2=True)
    def test_tenant_allowed_on_botocore_1_40(self):
        with mock.patch("django_ses._botocore_version", return_value=(1, 40, 0)):
            django_ses.SESBackend()

    @override_settings(AWS_SES_TENANT=None, USE_SES_V2=True)
    def test_old_botocore_allowed_without_tenant(self):
        with mock.patch("django_ses._botocore_version", return_value=(1, 20, 0)):
            django_ses.SESBackend()

    def test_botocore_version_parsing(self):
        for version, expected in (("1.40.0", (1, 40, 0)), ("1.9.253", (1, 9, 253)), ("1.40.0rc1", (1, 40, 0))):
            with mock.patch("botocore.__version__", version):
                self.assertEqual(django_ses._botocore_version(), expected)


@override_settings(EMAIL_BACKEND="tests.test_backend.FakeSESBackend")
class SESBackendTestReturn(TestCase):
    def setUp(self):
        django_ses.SESConnection = FakeSESConnection
        self.outbox = FakeSESConnection.outbox

    def tearDown(self):
        # Empty outbox everytime test finishes
        FakeSESConnection.outbox = []

    @override_settings(AWS_SES_FROM_EMAIL="my_default_from@example.com")
    def test_from_email(self):
        send_mail("subject", "body", "ignored_from@example.com", ["to@example.com"])
        self.assertEqual(self.outbox.pop()["Source"], "my_default_from@example.com")

    @override_settings(
        USE_SES_V2=True,
        AWS_SES_RETURN_PATH="return@example.com",
        AWS_SES_FROM_EMAIL="my_default_from@example.com",
    )
    def test_return_path(self):
        send_mail("subject", "body", "from@example.com", ["to@example.com"])
        message = self.outbox.pop()

        self.assertEqual(message["FromEmailAddress"], "my_default_from@example.com")
        self.assertEqual(message["FeedbackForwardingEmailAddress"], "return@example.com")


@override_settings(
    EMAIL_BACKEND="tests.test_backend.FakeSESBackend",
    AWS_SES_GLOBAL_ENDPOINT_ID="test123.g3h",
    USE_SES_V2=True,
)
class GlobalEndpointBackendTest(TestCase):
    """Test SESBackend with global endpoint ID"""

    def setUp(self):
        FakeSESConnection.outbox = []

    def test_backend_initialization_with_global_endpoint_id(self):
        """Test that backend initializes with global endpoint ID"""
        from django_ses import SESBackend

        backend = SESBackend()
        self.assertEqual(backend._global_endpoint_id, "test123.g3h")
        self.assertTrue(backend._use_ses_v2)

    def test_send_mail_includes_endpoint_id(self):
        """Test that send_email includes EndpointId parameter"""
        result = send_mail("Subject", "Body", "from@example.com", ["to@example.com"])
        self.assertEqual(result, 1)
        self.assertEqual(len(FakeSESConnection.outbox), 1)

        # Verify EndpointId is included in the parameters
        params = FakeSESConnection.outbox[0]
        self.assertIn("EndpointId", params)
        self.assertEqual(params["EndpointId"], "test123.g3h")


@override_settings(
    EMAIL_BACKEND="tests.test_backend.FakeSESBackend",
    AWS_SES_GLOBAL_ENDPOINT_ID="test123.g3h",
    USE_SES_V2=False,  # Intentionally wrong
)
class GlobalEndpointValidationTest(TestCase):
    """Test validation of global endpoint configuration"""

    def test_settings_global_endpoint_requires_v2(self):
        """Test that global endpoint ID in settings also requires USE_SES_V2=True"""
        from django_ses import SESBackend

        with self.assertRaises(ValueError) as cm:
            SESBackend()
        self.assertIn("USE_SES_V2=True", str(cm.exception))


@override_settings(
    EMAIL_BACKEND="tests.test_backend.FakeSESBackend",
    USE_SES_V2=True,
)
class GlobalEndpointDefaultTest(TestCase):
    """Test SESBackend without global endpoint ID (default behavior)"""

    def setUp(self):
        FakeSESConnection.outbox = []

    def test_send_mail_without_endpoint_id(self):
        """Test that send_email works normally without global endpoint ID"""
        result = send_mail("Subject", "Body", "from@example.com", ["to@example.com"])
        self.assertEqual(result, 1)

        # Verify EndpointId is NOT included when not configured
        params = FakeSESConnection.outbox[0]
        self.assertNotIn("EndpointId", params)


@override_settings(
    EMAIL_BACKEND="tests.test_backend.ClientErrorSESBackend",
    AWS_SES_AUTO_THROTTLE=None,
)
class FailSilentlyClientErrorTest(TestCase):
    """boto3 raises ClientError; fail_silently must swallow it. See #196."""

    def _message(self):
        return EmailMessage(
            subject="subject",
            body="body",
            from_email="from@example.com",
            to=["to@example.com"],
        )

    def test_send_fail_silently_swallows_client_error(self):
        result = self._message().send(fail_silently=True)
        self.assertEqual(result, 0)

    def test_send_raises_client_error_by_default(self):
        with self.assertRaises(ClientError):
            self._message().send()


@unittest.skipIf(django.VERSION < (6, 1), "MAILERS was added in Django 6.1")
class MailersTest(TestCase):
    """SESBackend must work as a Django 6.1+ MAILERS entry.

    Django 6.1 dropped ``fail_silently`` from ``BaseEmailBackend.__init__()``.
    A backend that still forwards it raises ``InvalidMailer`` when instantiated
    from a ``MAILERS`` alias.
    """

    @override_settings(MAILERS={"default": {"BACKEND": "django_ses.SESBackend"}})
    def test_instantiates_as_default_mailer(self):
        from django.core.mail import mailers

        backend = mailers["default"]
        self.assertIsInstance(backend, django_ses.SESBackend)
        self.assertEqual(backend.alias, "default")
        self.assertFalse(backend.fail_silently)
        self.assertAlmostEqual(backend._throttle, 0.5)

    @override_settings(
        MAILERS={
            "default": {
                "BACKEND": "django_ses.SESBackend",
                "OPTIONS": {"fail_silently": True, "aws_region_name": "eu-central-1", "aws_auto_throttle": 1.0},
            }
        }
    )
    def test_options_are_applied(self):
        from django.core.mail import mailers

        backend = mailers["default"]
        self.assertTrue(backend.fail_silently)
        self.assertEqual(backend._region_name, "eu-central-1")
        self.assertAlmostEqual(backend._throttle, 1.0)

    @override_settings(
        MAILERS={
            "default": {
                "BACKEND": "django_ses.SESBackend",
                "OPTIONS": {"aws_auto_throttle": None},
            }
        }
    )
    def test_aws_auto_throttle_can_be_disabled(self):
        from django.core.mail import mailers

        backend = mailers["default"]
        self.assertIsNone(backend._throttle)

    def test_no_deprecation_warning_from_legacy_settings(self):
        from django.utils.deprecation import RemovedInDjango70Warning

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            django_ses.SESBackend()

        self.assertEqual([w for w in caught if issubclass(w.category, RemovedInDjango70Warning)], [])
