Receiving emails
================

Before you start
----------------

SES delivers received emails through SNS, to the same webhook as the other
events. Install the ``events`` extra and add the ``SESEventWebhookView`` route
to your ``urls.py`` as described in :doc:`events`::

    pip install django-ses[events]

    # urls.py
    from django.urls import re_path
    from django_ses.views import SESEventWebhookView

    urlpatterns = [
        ...
        re_path(r'^ses/event-webhook/$', SESEventWebhookView.as_view(), name='handle-event-webhook'),
    ]

If you set ``AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS``, add the ARN of the SNS
topic you create below for receiving, or the webhook rejects the emails.

Setting up SES
--------------

In order to setup your AWS SES account to receive emails you should follow the
official `SES Email receiving setup`_ instructions. Here is a quick sum up:

1. Add an ``MX`` entry to your domain, pointing to ``inbound-smtp.us-east-1.amazonaws.com`` (or the region of your choice).
2. Create a new rule set in the ``Email receiving`` section.
3. Create a new rule in the newly created rule set.
4. Create a new recipient condition for that rule. In the ``actions`` step pick
   either ``Publish to Amazon SNS topic`` or ``Deliver to S3 bucket``. Also create
   a new SNS topic. That should point to the webhook URL from above (e.g.,
   ``https://your-django-ses-app/ses/event-webhook/``).
   Don't enable raw message delivery.

The difference between ``SNS`` and ``S3`` in the 4th step is that ``SNS`` will
deliver the entire email message (headers, subject, content and attachments)
directly to your endpoint; ``S3``, on the other hand, will store the email message
in a ``S3`` bucket and will deliver to your endpoint the bucket name and the
file path, then your webhook handler should fetch that file from the ``S3`` bucket
in order to get the actual email object.

The ``SNS`` way is easier to setup, but it only supports messages up to 150kb,
including headers.

Depending which method you selected in step 4 you should inherit either from the
``SnsHandler`` or the ``S3Handler`` class and create your own handler.
You should then set the path of your handler in the ``AWS_SES_INBOUND_HANDLER``
setting (e.g., ``AWS_SES_INBOUND_HANDLER='my_app.service.MyReceiver'``).

Example

.. code-block:: python

   from django_ses.inbound import SnsHandler

   class MyReceiver(SnsHandler):
       def process(self):
           print(self.email.get("subject"))
           print(self.email.get("plain_text"))


The email parsing logic in Django-SES has been kept simple in order to avoid
extra dependencies. If you wish to parse emails yourself or with a third party
package, you can reimplement the ``parse_email`` method:

.. code-block:: python

   import mailparser
   from django_ses.inbound import SnsHandler

   class MyReceiver(SnsHandler):
       def parse_email(self, content):
           return mailparser.parse_from_bytes(content)

       def process(self):
           print(self.email.subject)
           print(self.email.body)


.. _SES Email receiving setup: https://docs.aws.amazon.com/ses/latest/dg/receiving-email-setting-up.html
