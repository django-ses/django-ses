Full List of Settings
=====================

``AWS_ACCESS_KEY_ID``, ``AWS_SECRET_ACCESS_KEY``
  Optional. Your API keys for Amazon SES. Leave them unset to let boto3 find
  credentials on its own, such as from environment variables or an IAM role
  (https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html).

``AWS_SES_ACCESS_KEY_ID``, ``AWS_SES_SECRET_ACCESS_KEY``
  Optional. Alternative API keys for Amazon SES, used instead of
  ``AWS_ACCESS_KEY_ID`` and ``AWS_SECRET_ACCESS_KEY``. This is useful in
  situations where you would like to use separate access keys for different
  AWS services.

``AWS_SESSION_PROFILE``
  Optional. The name of a profile in your AWS config files
  (https://docs.aws.amazon.com/cli/v1/userguide/cli-configure-files.html).
  When set, the email backend takes its credentials from that profile and
  ignores the access key and session token settings. Default is ``None``.

``AWS_SES_SESSION_TOKEN``, ``AWS_SESSION_TOKEN``
  Optional. The session token to use when the keys are temporary credentials.
  ``AWS_SES_SESSION_TOKEN`` is used if set; otherwise ``AWS_SESSION_TOKEN``.
  Details:
  https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp.html
  https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_use-resources.html

``AWS_SES_REGION_NAME``, ``AWS_SES_REGION_ENDPOINT``
  Optionally specify what region your SES service is using. Note that this is
  required if your SES service is not using us-east-1, as omitting these settings
  implies this region. Details:
  http://readthedocs.org/docs/boto/en/latest/ref/ses.html#boto.ses.regions
  http://docs.aws.amazon.com/general/latest/gr/rande.html

``AWS_DEFAULT_REGION``
  Optional. The region to use when ``AWS_SES_REGION_NAME`` isn't set. Default
  is ``'us-east-1'``.

``AWS_SES_REGION_ENDPOINT_URL``
  Optional. The full URL of the SES endpoint, including the scheme, such as
  ``'https://email.us-west-2.amazonaws.com'``. When set,
  ``AWS_SES_REGION_ENDPOINT`` is ignored. Default is ``'https://'`` followed by
  ``AWS_SES_REGION_ENDPOINT``.

``AWS_SES_AUTO_THROTTLE``
  Optional. The safety factor applied to your SES sending rate limit (see
  :doc:`installation`). Set it to ``None`` to turn off automatic throttling.
  Default is ``0.5``.

``AWS_SES_CONFIG``
  Optional. A ``botocore.config.Config`` object to pass to the boto3 SES
  client, for example to set retries or timeouts. Default is ``None``. See
  https://botocore.amazonaws.com/v1/documentation/api/latest/reference/config.html

``USE_SES_V2``
  Optional. If you want to use client v2, you'll need to add `USE_SES_V2=True`.
  Some settings will need this flag enabled.
  See https://boto3.amazonaws.com/v1/documentation/api/1.26.31/reference/services/sesv2.html#id87

``AWS_SES_GLOBAL_ENDPOINT_ID``
  Optional. The ID of your AWS SES Global Endpoint (Multi-Region Endpoint).
  Example: ``'abcdef12.g3h'``. When set, django-ses will include the
  ``EndpointId`` parameter in SES API calls for multi-region high availability
  and automatic failover. **Requires USE_SES_V2=True** (SES API v2 only).
  Default is ``None``. See :doc:`global-endpoint` for setup instructions.

``AWS_SES_FROM_EMAIL``
  Optional. The email address to be used as the "From" address for the email. The address that you specify has to be verified.
  For more information please refer to https://boto3.amazonaws.com/v1/documentation/api/1.26.31/reference/services/sesv2.html#SESV2.Client.send_email

``AWS_SES_RETURN_PATH``
  Optional. Use `AWS_SES_RETURN_PATH` to receive complaint notifications
  You must use the v2 client by setting `USE_SES_V2=True` for this setting to work, otherwise it is ignored.
  https://docs.aws.amazon.com/ses/latest/APIReference-V2/API_SendEmail.html#API_SendEmail_RequestSyntax

``AWS_SES_CONFIGURATION_SET``
  Optional. Use this to mark your e-mails as from being from a particular SES
  Configuration Set. Set this to a string if you want all messages to have the
  same configuration set.  Set this to a callable if you want to set
  configuration set on a per message basis.

``AWS_SES_TENANT``
  Optional. The name of the Amazon SES tenant through which to send. Set this
  to a string to use one tenant for all messages, or a callable to select a
  tenant per message (return ``None`` to skip the tenant). A message's
  ``X-SES-TENANT`` header overrides it. Requires ``USE_SES_V2 = True`` and
  boto3/botocore 1.40.0 or newer. Default is ``None``.

``TIME_ZONE``
  Default Django setting, optionally set this. Details:
  https://docs.djangoproject.com/en/dev/ref/settings/#time-zone

``DKIM_DOMAIN``, ``DKIM_PRIVATE_KEY``
  Optional. If these settings are defined and the pydkim_ module is installed
  then email messages will be signed with the specified key.   You will also
  need to publish your public key on DNS; the selector is set to ``ses`` by
  default.  See http://dkim.org/ for further detail.

``DKIM_SELECTOR``
  Optional. The DKIM selector, the ``ses`` in ``ses._domainkey.example.com``.
  Default is ``'ses'``.

``DKIM_HEADERS``
  Optional. The headers to sign with DKIM (see :doc:`dkim`). Default is
  ``['From', 'To', 'Cc', 'Subject']``.

``AWS_SES_SOURCE_ARN``
  Instruct Amazon SES to use a domain from another account.
  For more information please refer to https://docs.aws.amazon.com/ses/latest/DeveloperGuide/sending-authorization-delegate-sender-tasks-email.html

``AWS_SES_FROM_ARN``
  Instruct Amazon SES to use a domain from another account.
  For more information please refer to https://docs.aws.amazon.com/ses/latest/DeveloperGuide/sending-authorization-delegate-sender-tasks-email.html

``AWS_SES_RETURN_PATH_ARN``
  Instruct Amazon SES to use a domain from another account.
  For more information please refer to https://docs.aws.amazon.com/ses/latest/DeveloperGuide/sending-authorization-delegate-sender-tasks-email.html

``AWS_SES_VERIFY_EVENT_SIGNATURES``, ``AWS_SES_VERIFY_BOUNCE_SIGNATURES``
  Optional. Default is True. Verify the contents of the message by matching the signature
  you recreated from the message contents with the signature that Amazon SNS sent with the message.
  See https://docs.aws.amazon.com/sns/latest/dg/sns-verify-signature-of-message.html for further detail.

``AWS_SNS_EVENT_CERT_TRUSTED_DOMAINS``, ``AWS_SNS_BOUNCE_CERT_TRUSTED_DOMAINS``
  Optional. The list of domains django-ses trusts when it downloads the
  certificate that signs an SNS message (see
  ``AWS_SES_VERIFY_EVENT_SIGNATURES``). Subdomains are trusted too: with
  ``amazonaws.com``, a certificate from ``sns.us-east-1.amazonaws.com`` is
  accepted. ``AWS_SNS_EVENT_CERT_TRUSTED_DOMAINS`` is used if set; otherwise
  ``AWS_SNS_BOUNCE_CERT_TRUSTED_DOMAINS``, its older name. Default is
  ``['amazonaws.com', 'amazon.com']``.

``AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS``
  Optional, but strongly recommended. Default is an empty list, which accepts
  notifications and subscription confirmations from any SNS topic. A valid
  SNS signature only proves a message came from *an* AWS SNS topic, not that
  it came from *your* topic -- anyone with an AWS account can create their
  own topic, have AWS sign a notification, and POST that message to your
  webhook. Set this to a list of the topic ARN(s) you actually publish SES
  events to (e.g. ``["arn:aws:sns:us-east-1:123456789012:ses-events"]``) to
  reject anything else.

``AWS_SES_ADD_BOUNCE_TO_BLACKLIST``
  If set to ``True`` (default ``False``) email addresses that triggered a
  permanent bounce will be added to the blacklist: a bounce whose ``bounceType``
  is ``Permanent``, for each recipient whose status is in the ``5xx`` range or
  missing. A ``Transient`` or ``Undetermined`` bounce, such as a full mailbox,
  adds no address, even with a ``5xx`` status. Note that emails will be stored
  in lowercase. The bounce details SES sent (bounce type and sub-type, status,
  action, diagnostic code, reporting MTA, timestamp and feedback ID) are stored
  in the ``reason`` field of ``BlacklistedEmail``. See :doc:`blacklist`.

``AWS_SES_ADD_COMPLAINT_TO_BLACKLIST``
  If set to ``True`` (default ``False``) email addresses that triggered a complaint
  will be added to the blacklist. Note that emails will be stored in lowercase.
  The complaint details SES sent (feedback type, sub-type, user agent,
  timestamp and feedback ID) are stored in the ``reason`` field of
  ``BlacklistedEmail``. See :doc:`blacklist`.

``AWS_SES_USE_BLACKLIST``
  If set to ``True`` (default ``False``), calls to the ``send_mail()`` method will
  cause the recipients to be filtered using the blacklist. Any recipient that
  exists in the blacklist will be removed from the email.
  You must add ``django-ses`` to ``INSTALLED_APPS`` and run migrations to get
  the database models required for this feature. See :doc:`blacklist`.

``AWS_SES_INBOUND_ACCESS_KEY_ID``
  If you're inheriting from the ``S3Handler``, you should set this so that
  Django-SES can fetch the actual email message. Make sure to attach the right
  permission policies to the IAM.

``AWS_SES_INBOUND_SECRET_ACCESS_KEY``
  Check ``AWS_SES_INBOUND_ACCESS_KEY_ID``.

``AWS_SES_INBOUND_SESSION_TOKEN``
  Optional. The session token to use with ``AWS_SES_INBOUND_ACCESS_KEY_ID``
  and ``AWS_SES_INBOUND_SECRET_ACCESS_KEY`` when they are temporary
  credentials.

``AWS_SES_INBOUND_HANDLER``
  Required to receive emails. Set this to the path where your handler is
  (e.g., ``my_app.service.MyReceiver``); see :doc:`receiving`. Default is
  ``None``: received emails are then ignored, and a warning is logged once
  per process.

.. _pydkim: http://hewgill.com/pydkim/
