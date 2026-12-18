Django Built-in Error Emails
==============================

If you'd like Django's `Built-in Email Error Reporting`_ to function properly
(actually send working emails), you'll have to explicitly set the
``SERVER_EMAIL`` setting to one of your SES-verified addresses. Otherwise, your
error emails will all fail and you'll be blissfully unaware of a problem.

*Note:* You will need to sign up for SES_ and verify any emails you're going
to use in the `from_email` argument to `django.core.mail.send_email()`. Boto_
has a `verify_email_address()` method: https://github.com/boto/boto/blob/master/boto/ses/connection.py

.. _SES: http://aws.amazon.com/ses/
.. _Boto: http://boto.cloudhackers.com/
.. _Built-in Email Error Reporting: https://docs.djangoproject.com/en/dev/howto/error-reporting/
