Overview
========

Using Django directly
---------------------

Amazon SES allows you to also setup usernames and passwords. If you do configure
things that way, you do not need this package. The Django default email backend
is capable of authenticating with Amazon SES and correctly sending email.

Using django-ses gives you additional features like deliverability reports that
can be hard and/or cumbersome to obtain when using the SMTP interface.


Why SES instead of SMTP?
------------------------
Configuring, maintaining, and dealing with some complicated edge cases can be
time-consuming. Sending emails with Django-SES might be attractive to you if:

* You don't want to maintain mail servers.
* You are already deployed on EC2 (In-bound traffic to SES is free from EC2
  instances).
* You need to send a high volume of email.
* You don't want to have to worry about PTR records, Reverse DNS, email
  whitelist/blacklist services.
* You want to improve delivery rate and inbox cosmetics by DKIM signing
  your messages using SES's Easy DKIM feature.
* Django-SES is a truly drop-in replacement for the default mail backend.
  Your code should require no changes.

Why SES instead of IMAP/POP?
----------------------------

Configuring, maintaining, and dealing with some complicated edge cases can be
time-consuming. Receiving emails with Django-SES might be attractive to you if:

* You don't want to maintain mail servers.
* You want programmatic access to received emails.
* You want to react to received emails as soon as they are received.
