Installation
============
Assuming you've got Django_ installed, you'll just need to install django-ses::

    pip install django-ses


To receive bounces or webhook events install the events "extra"::

    pip install django-ses[events]

Add the following to your settings.py::

    EMAIL_BACKEND = 'django_ses.SESBackend'

    # These are optional if you are using AWS IAM Roles https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html
    AWS_ACCESS_KEY_ID = 'YOUR-ACCESS-KEY-ID'
    AWS_SECRET_ACCESS_KEY = 'YOUR-SECRET-ACCESS-KEY'
    # https://docs.aws.amazon.com/cli/v1/userguide/cli-configure-files.html
    AWS_SESSION_PROFILE = 'YOUR-PROFILE-NAME'
    # Additionally, if you are not using the default AWS region of us-east-1,
    # you need to specify a region, like so:
    AWS_SES_REGION_NAME = 'us-west-2'
    AWS_SES_REGION_ENDPOINT = 'email.us-west-2.amazonaws.com'

    # If you want to use the SESv2 client
    USE_SES_V2 = True

    # If you want to use SES Global Endpoint (Multi-Region Endpoint) for high availability
    AWS_SES_GLOBAL_ENDPOINT_ID = 'abcdef12.g3h'  # Your global endpoint ID
    USE_SES_V2 = True  # Required for global endpoints

Alternatively, instead of `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, you
can include the following two settings values. This is useful in situations
where you would like to use a separate access key to send emails via SES than
you would to upload files via S3::

    AWS_SES_ACCESS_KEY_ID = 'YOUR-ACCESS-KEY-ID'
    AWS_SES_SECRET_ACCESS_KEY = 'YOUR-SECRET-ACCESS-KEY'

Now, when you use ``django.core.mail.send_mail``, Simple Email Service will
send the messages by default.

On Django 6.1+ you can instead use the ``MAILERS`` setting, which replaces
``EMAIL_BACKEND`` in Django 7.0::

    MAILERS = {
        "default": {"BACKEND": "django_ses.SESBackend"},
    }

The ``AWS_*`` settings above are still read, so nothing else needs to change.
Any ``SESBackend`` constructor argument may also be given per-mailer under
``OPTIONS``::

    MAILERS = {
        "default": {
            "BACKEND": "django_ses.SESBackend",
            "OPTIONS": {"aws_region_name": "us-west-2"},
        },
    }

Note that ``OPTIONS`` values are passed to ``SESBackend`` verbatim. In
particular, ``aws_region_endpoint`` must include the scheme
(``https://email.us-west-2.amazonaws.com``), whereas the
``AWS_SES_REGION_ENDPOINT`` setting does not.

Since SES imposes a rate limit and will reject emails after the limit has been
reached, django-ses will attempt to conform to the rate limit by querying the
API for your current limit and then sending no more than that number of
messages in a two-second period (which is half of the rate limit, just to
be sure to stay clear of the limit). This is controlled by the following setting::

    AWS_SES_AUTO_THROTTLE = 0.5 # (default; safety factor applied to rate limit)

To turn off automatic throttling, set this to None.

Check out the ``example`` directory for more information.

Knowing when an email was sent
------------------------------

django-ses sends the ``message_sent`` signal for each message that SES
accepts. Use it to know when an email was sent. Keep in mind that the
``extra_headers`` field of the message will contain the ``message_id`` that AWS
SES assigned to the email, which means you could use this event to store emails
and cross-reference them later if/when you receive a bounce/complaint. For
example::

    from django_ses.signals import message_sent
    from django.dispatch import receiver


    @receiver(message_sent)
    def sent_handler(sender, message,  *args, **kwargs):
        ...

.. _Django: http://djangoproject.com

Requirements
------------
django-ses requires supported version of Django or Python.
