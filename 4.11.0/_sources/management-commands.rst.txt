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
----------------------

The ``blacklist`` command adds, removes, lists and searches blacklisted
addresses. See :doc:`blacklist`.
