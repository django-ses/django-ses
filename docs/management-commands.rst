Django SES Management Commands
==============================

To use these you must include ``django_ses`` in your INSTALLED_APPS.

Managing Verified Email Addresses
---------------------------------

Manage verified email addresses through the management command::

    python manage.py ses_email_address --list

Add emails to the verified email list through::

    python manage.py ses_email_address --add john.doe@example.com

Remove emails from the verified email list through::

    python manage.py ses_email_address --delete john.doe@example.com

You can toggle the console output through setting the verbosity level::

    python manage.py ses_email_address --list --verbosity 0


Collecting Sending Statistics
-----------------------------

To collect and store SES sending statistics in the database, run::

    python manage.py get_ses_statistics

Sending statistics are aggregated daily (UTC time). Stats for the latest day
(when you run the command) may be inaccurate if run before end of day (UTC).
If you want to keep your statistics up to date, setup ``cron`` to run this
command a short time after midnight (UTC) daily.


Managing the blacklist
-----------------------------

To manage the blacklist (add, remote, list), run::

    python manage.py blacklist

Each blacklisted email has a ``reason`` field that says why it was added. For a
bounce or a complaint, it holds the details SES sent. When adding an email by
hand, pass the reason with ``--reason``::

    python manage.py blacklist --add foo@example.com --reason "Asked to stop receiving emails"

An email that is already blacklisted keeps its reason. If its reason is blank
(such as an email blacklisted before the ``reason`` field existed), the next
bounce, complaint or ``--add --reason`` stores one.
