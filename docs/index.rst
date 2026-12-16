Django-SES
==========

Django-SES is a drop-in mail backend for Django_. Instead of sending emails
through a traditional SMTP mail server, Django-SES routes email through
Amazon Web Services' excellent Simple Email Service (SES_).

Django-SES can also receive emails using `SES Email receiving`_, and turn SES
bounces, complaints and other events into Django signals.

.. _SES: http://aws.amazon.com/ses/
.. _Django: http://djangoproject.com
.. _SES Email receiving: https://docs.aws.amazon.com/ses/latest/dg/receiving-email.html

Quick start
-----------
Install django-ses::

    pip install django-ses

Add the following to your settings.py::

    EMAIL_BACKEND = 'django_ses.SESBackend'

    # These are optional if you are using AWS IAM Roles https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html
    AWS_ACCESS_KEY_ID = 'YOUR-ACCESS-KEY-ID'
    AWS_SECRET_ACCESS_KEY = 'YOUR-SECRET-ACCESS-KEY'
    # Additionally, if you are not using the default AWS region of us-east-1,
    # you need to specify a region, like so:
    AWS_SES_REGION_NAME = 'us-west-2'
    AWS_SES_REGION_ENDPOINT = 'email.us-west-2.amazonaws.com'

Now, when you use ``django.core.mail.send_mail``, Simple Email Service will
send the messages by default.

See :doc:`installation` for the other options.


.. toctree::
   :caption: Getting started
   :maxdepth: 2

   overview
   installation

.. toctree::
   :caption: Sending
   :maxdepth: 2

   configuration-sets
   tenants
   global-endpoint
   dkim
   identity-owners
   proxy
   error-emails

.. toctree::
   :caption: Events & receiving
   :maxdepth: 2

   events
   blacklist
   receiving

.. toctree::
   :caption: Admin & stats
   :maxdepth: 2

   stats
   management-commands

.. toctree::
   :caption: Reference
   :maxdepth: 1

   settings
   changelog

.. toctree::
   :caption: Development
   :maxdepth: 2

   contributing
