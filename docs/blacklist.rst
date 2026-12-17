Blacklist
=========

django-ses can keep a blacklist of email addresses that bounced or complained,
and stop sending emails to them.

Set up
------

The blacklist is stored in the database, so add ``django_ses`` to
``INSTALLED_APPS`` and run the migrations::

    python manage.py migrate

Adding addresses automatically
------------------------------

Bounces and complaints reach django-ses through the SNS webhook, so set that
up first (see :doc:`events`). Then turn on the kinds of notification that
should add addresses to the blacklist::

    AWS_SES_ADD_BOUNCE_TO_BLACKLIST = True
    AWS_SES_ADD_COMPLAINT_TO_BLACKLIST = True

Only permanent bounces add addresses: a bounce whose ``bounceType`` is
``Permanent``, for each recipient whose status is in the ``5xx`` range or
missing. A ``Transient`` or ``Undetermined`` bounce, such as a full mailbox,
adds no address. A complaint adds every address it reports.

Addresses are stored in lowercase. Each blacklisted address has a ``reason``
field that says why it was added. For a bounce or a complaint, it holds the
details SES sent, such as the bounce type, status and diagnostic code, or the
complaint's feedback type.

Filtering recipients
--------------------

To stop sending emails to blacklisted addresses, set::

    AWS_SES_USE_BLACKLIST = True

The email backend then removes blacklisted addresses from the To, Cc and Bcc
recipients of every message, comparing them case-insensitively. If no
recipient is left, the message is not sent.

Managing the blacklist by hand
------------------------------

Use the ``blacklist`` management command to add, remove, list or search
blacklisted addresses.

Add an address, with an optional reason::

    python manage.py blacklist --add foo@example.com --reason "Asked to stop receiving emails"

An address that is already blacklisted keeps its reason. If its reason is blank
(such as an address blacklisted before the ``reason`` field existed), the next
bounce, complaint or ``--add --reason`` stores one.

Remove an address::

    python manage.py blacklist --delete foo@example.com

List every blacklisted address, with its reason below it::

    python manage.py blacklist --list

Search for addresses that contain some text, ignoring case::

    python manage.py blacklist --search example.com

``--list`` and ``--search`` show 1000 addresses at a time. Use ``--page`` to
see the next ones, and ``--limit`` to change how many are shown (``0`` shows
them all)::

    python manage.py blacklist --list --page 2 --limit 100

See also the ``AWS_SES_ADD_BOUNCE_TO_BLACKLIST``,
``AWS_SES_ADD_COMPLAINT_TO_BLACKLIST`` and ``AWS_SES_USE_BLACKLIST`` entries
in :doc:`settings`.
