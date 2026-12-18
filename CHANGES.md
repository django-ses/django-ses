# Change Log

For a list of releases, see: https://github.com/django-ses/django-ses/releases/

## Upcoming (dev)

The following changes are not yet released, but are code complete:

Pulls and Issues:
- None

Features:
- None

Changes:
- None

Deprecations:
- None

Fixes:
- None

## Current

**4.11.1**

`AWS_SES_INBOUND_HANDLER` defaulted to `django_ses.inbound.raw_handler`, which
doesn't exist, so received emails were dropped with a misleading "Class
raw_handler not found" error when the setting wasn't set. It now defaults to
`None`, and received emails are ignored with a warning, logged once per
process, that says the setting isn't set.

The webhook returned a 500 when `AWS_SES_INBOUND_HANDLER` had no dot (such as
`"MyReceiver"`), or when importing the handler's module raised an `ImportError`
other than `ModuleNotFoundError`, so SNS kept retrying the delivery. Received
emails are now ignored, and an error that names the setting's value is logged.

The certificate-domain security warning told you to configure
`EVENT_CERT_DOMAINS`, which isn't a setting. It now names
`AWS_SNS_EVENT_CERT_TRUSTED_DOMAINS`.

The documentation moved from the README to
https://django-ses.github.io/django-ses/, built with Sphinx from the `docs/`
folder and published to GitHub Pages, with the docs of each release from now on
kept under their own version (#337).

Pulls:
  - https://github.com/django-ses/django-ses/pull/400
  - https://github.com/django-ses/django-ses/pull/401
  - https://github.com/django-ses/django-ses/pull/402

## Past

**4.11.0**

Drop support for Python 3.10; require Python 3.11 or newer.

With `AWS_SES_USE_BLACKLIST` enabled, `filter_blacklisted_recipients` no longer
rewrites recipients to a lowercased bare address. A recipient that is not
blacklisted keeps its display name and original case (for example
`Ann Example <Ann@Example.com>`). Blacklist matching stays case-insensitive.

Refresh ``poetry.lock`` and pin ``filelock`` in the dev group so the remaining
Dependabot alerts on the locked ``filelock`` row can clear.

Pulls:
  - https://github.com/django-ses/django-ses/pull/396
  - https://github.com/django-ses/django-ses/pull/398

**4.10.0**

`BlacklistedEmail` has a new `reason` field that says why an address was
blacklisted. A bounce stores the bounce details SES sent for that recipient
(bounce type and sub-type, status, action, diagnostic code, reporting MTA,
timestamp and feedback ID), and a complaint stores the complaint details
(feedback type, sub-type, user agent, timestamp and feedback ID). The
`blacklist` command takes `--reason` with `--add`. An address that is already
blacklisted keeps its reason, unless it is blank: then the next bounce,
complaint or `--add --reason` stores one. Run `migrate` to add the column;
existing rows get a blank reason.

`django_ses.utils` is now a package, split into `django_ses.utils.sns` (SNS
message verification and subscriptions), `django_ses.utils.events` (reading
bounce and complaint events) and `django_ses.utils.blacklist`. Everything
public is still importable from `django_ses.utils`. Two things change:
- A test that patches something a function looks up in its own module must
  patch the submodule now, e.g. `django_ses.utils.sns.urlopen` instead of
  `django_ses.utils.urlopen`. Patching `django_ses.utils.verify_event_message`
  still works, also for the deprecated `verify_bounce_message`.
- SNS messages are logged by the `django_ses.utils.sns` logger instead of
  `django_ses.utils`. A logging config for `django_ses.utils` or `django_ses`
  still receives them.

Drop support for Python 3.8 and 3.9; require Python 3.10 or newer. Remove the
``backports.zoneinfo`` dependency (stdlib ``zoneinfo`` only).

Refresh `poetry.lock` so Dependabot security alerts on locked transitive
dependencies can clear under the new Python floor.

Pulls:
  - https://github.com/django-ses/django-ses/pull/390
  - https://github.com/django-ses/django-ses/pull/391
  - https://github.com/django-ses/django-ses/pull/392

**4.9.1**

`AWS_SES_ADD_BOUNCE_TO_BLACKLIST` blacklists an address only for a bounce whose
`bounceType` is `Permanent`. Before, any recipient with a `5.x.x` status was
blacklisted, also in a `Transient` bounce such as a full mailbox
(`MailboxFull`, `5.2.2`) or a message that is too large (`MessageTooLarge`,
`5.3.4`), so an address that can receive email again was blocked for good when
`AWS_SES_USE_BLACKLIST` is on.

Pulls:
  - https://github.com/django-ses/django-ses/pull/389


**4.9.0**

Add support for sending email through an Amazon SES tenant with the
`AWS_SES_TENANT` setting (string or per-message callable) or an
`X-SES-TENANT` message header. Requires SES v2 and boto3/botocore 1.40.0+
(Python 3.9+); `SESBackend` raises `ValueError` if `AWS_SES_TENANT` is set
with an older botocore.

`send_messages()` now treats boto3 `ClientError` as a send failure when
`fail_silently` is true. Previously only urllib3 `ResponseError` was
caught, so `EmailMessage.send(fail_silently=True)` still raised when SES
rejected the message.

`get_ses_statistics` refreshes a stored daily row when any of the four
aggregate counters changes. Previously an existing row was updated only
when delivery attempts changed, so bounces, complaints, and rejects could
stay stale.

README examples for a custom inbound email parser and the statistics URL
configuration now use valid imports.

Pulls:
  - https://github.com/django-ses/django-ses/pull/379
  - https://github.com/django-ses/django-ses/pull/381
  - https://github.com/django-ses/django-ses/pull/384
  - https://github.com/django-ses/django-ses/pull/385

**4.8.2**

Keep the test suite compatible with Python 3.8 and 3.9. Parenthesized
`with` statements, introduced by formatting for Python 3.14, are a syntax
error on those versions, so `tests.test_views` failed to import. Ruff's
target version is now 3.8, matching the oldest Python in the CI matrix.

Pulls:
  - https://github.com/django-ses/django-ses/pull/380

**4.8.1**

Security: the SES event webhook now rejects notifications and subscription
confirmations from SNS topics not listed in the new
`AWS_SNS_EVENT_TRUSTED_TOPIC_ARNS` setting. Previously, signature
verification alone gated the webhook, which proves a message came from
some AWS SNS topic but not from the operator's own topic; anyone with an
AWS account could POST a genuinely AWS-signed notification from their own
topic and have their content processed, including bounce/complaint events
used to populate the blacklist. The new setting defaults to an empty list,
which preserves existing behaviour, so operators should set it to their
real topic ARN(s). `SubscribeURL` fetches during subscription confirmation
are also restricted to https SNS service hosts.

**4.8.0**

Add support for Django 6.1, including use as a `MAILERS` backend.

`SESBackend` no longer forwards `fail_silently` to `BaseEmailBackend.__init__()`.
Django 6.1 removed that argument: forwarding it raised `InvalidMailer` when the
backend was instantiated from a `MAILERS` alias, and emitted a
`RemovedInDjango70Warning` otherwise.

Pulls:
  - https://github.com/django-ses/django-ses/pull/376
  - https://github.com/django-ses/django-ses/pull/374
  - https://github.com/django-ses/django-ses/pull/372
  - https://github.com/django-ses/django-ses/pull/375

**4.7.2**

Handle bounce with bounceType when status is missing

Pulls:
  - https://github.com/django-ses/django-ses/pull/369

Issues:

  - https://github.com/django-ses/django-ses/pull/368

**4.7.1**

Re-add Django 3.2 support

**4.7.0**

Add Global Endpoint (Multi-Region) support

Pulls:
  - https://github.com/django-ses/django-ses/pull/367

Issues:

  - N/A

**4.6.0**

Add Django 6 and python 3.13/3.14 support.

Pulls:
  - https://github.com/django-ses/django-ses/pull/365
  - https://github.com/django-ses/django-ses/pull/364

Issues:

  - https://github.com/django-ses/django-ses/issues/362


## Past

**4.5.0**

Updates how settings are declared to allow @override_settings to work.
Also adds typing for settings and removes hackiness from tests.

Pulls:
  - https://github.com/django-ses/django-ses/pull/358
  - https://github.com/django-ses/django-ses/pull/360

Issues:

  - https://github.com/django-ses/django-ses/issues/359

**4.4.0**

Add a signal for message sent.

Pulls:
  - https://github.com/django-ses/django-ses/pull/347

Issues:

  - https://github.com/django-ses/django-ses/issues/346

**4.3.2**

Don't require `django-ses` to be in `INSTALLED_APPS` unless using the blacklist feature.

Pulls:
  - https://github.com/django-ses/django-ses/pull/344

Issues:

  - https://github.com/django-ses/django-ses/issues/343

**4.3.1**

Fix bug where a single blacklisted email causes all messages to be skipped

Pulls:
  - https://github.com/django-ses/django-ses/pull/342

Issues:

  - https://github.com/django-ses/django-ses/issues/241

**4.3.0**

New feature: receiving emails. This must be manually configured if you wish to use it.

Please check README updates and PR below for details. Enjoy!

Pulls:
  - https://github.com/django-ses/django-ses/pull/338

Issues:

  - https://github.com/django-ses/django-ses/issues/257

**4.2.0**

Automatic handling of bounce and complaint events, managed with a blacklist

Pulls:
  - https://github.com/django-ses/django-ses/pull/331

**4.1.1**

Drop requirement for pytz

Pulls:
  - https://github.com/django-ses/django-ses/pull/329

**4.1.0**

Adds support for AWS Session Profile with a new setting.

This is a minor bump due to the new setting, it also changes the way the
connection is initialized, see [here](https://github.com/django-ses/django-ses/pull/323/files#diff-0cbba929f061bb8c1faa375bac96beeb00879395919333f2c0a0791e8a9265a7R109).


Pulls:
  - https://github.com/django-ses/django-ses/pull/323

Issues:

  - https://github.com/django-ses/django-ses/issues/322

**4.0.0**

Drops support for Django 2 and python 3.7

Pulls:
  - https://github.com/django-ses/django-ses/pull/318
  - https://github.com/django-ses/django-ses/pull/321

**3.6.0**

Fixes unicode surrogate issues from 3.11.9 and 3.12.3

Pulls:
  - https://github.com/django-ses/django-ses/pull/316

Issues:

  - https://github.com/django-ses/django-ses/issues/315

**3.5.1/3.5.2**

Double release because the wrong commit was tagged, sorry.

Pulls:
  - https://github.com/django-ses/django-ses/pull/281
  - https://github.com/django-ses/django-ses/pull/291
  - https://github.com/django-ses/django-ses/pull/289
  - https://github.com/django-ses/django-ses/pull/284


**3.5.0**

Pulls:
  - https://github.com/django-ses/django-ses/pull/284

Fixes:
  - Security issue in certificate domain validation, see https://github.com/django-ses/django-ses/security/advisories/GHSA-qg36-9jxh-fj25

**3.4.1**

Pulls:
  - https://github.com/django-ses/django-ses/pull/279

Fixes:
  - https://github.com/django-ses/django-ses/issues/278
  - Fix for: "Invalid type for parameter FeedbackForwardingEmailAddress, value: None"

**3.4.0**

Pulls:
  - https://github.com/django-ses/django-ses/pull/276

Fixes:
  - BREAKING CHANGE: New behavior of `AWS_SES_RETURN_PATH` to only be used for bounces/returns.
  - Add `AWS_SES_FROM_EMAIL` to use as `from` address.
  - See https://github.com/django-ses/django-ses/pull/276/files#r1169200001 for example.

**3.3.0**

Pulls:
  - https://github.com/django-ses/django-ses/pull/267
  - https://github.com/django-ses/django-ses/pull/269

Fixes:
  - Support of SESv2 client. Fixes #229.

**3.2.2**

Pulls:
  - https://github.com/django-ses/django-ses/pull/263

Fixes:
  - Support newer versions of cryptography (loosen required version)
    Fixes #262.

**3.2.1**

Pulls:
  - https://github.com/django-ses/django-ses/pull/264

Fixes:
  - Support different versions of requests (loosen required version)
    Fixes #262. See also #263.

**3.2.0**

Pulls:
  - https://github.com/django-ses/django-ses/pull/259

Fixes:
  - Use eventType and fall back to notificationType consistently for SES events.
    Fixes #174.


**3.1.2**

Pulls:
  - https://github.com/django-ses/django-ses/pull/255
  - https://github.com/django-ses/django-ses/pull/254
  - https://github.com/django-ses/django-ses/pull/252
  - https://github.com/django-ses/django-ses/pull/246


Features:
  - Upgrade importlib-metadata

**3.1.0**

Pulls:
  - https://github.com/django-ses/django-ses/pull/250

Features:
  - Add support for temporary AWS credentials using session token.

**3.0.1**

Pulls:
 - https://github.com/django-ses/django-ses/issues/242

Fixes:
 - Ensures that notification verification works even when notifications lack
   certain fields.

**3.0.0**

Pulls and Issues:
 - https://github.com/django-ses/django-ses/pull/238
   - https://github.com/django-ses/django-ses/issues/232
 - https://github.com/django-ses/django-ses/pull/239
   - https://github.com/django-ses/django-ses/issues/182
   - https://github.com/django-ses/django-ses/issues/176

Features:
 - AWS certificates fetched by the notification verifier are now cached.
   Previously, each notification that you received and verified would perform
   an HTTP GET to AWS to download the certificate. This was unnecessary and has
   been replaced with a simple in-memory cache.
 - The repository now uses poetry and a pyproject.toml file for dependency and
   metadata management. This fixes #232, and lands support for Python 3.10
   while tidying up a bunch of older Python files (setup.py, manifest.in, and
   AUTHORS are all removed).
 - The README has been updated and simplified.
 - A new GitHub Action will auto-release tagged commits to PyPi.
 - Verification tests now verify their cryptographic functions against real
   data and a real certificate.

Changes:
 - The dependency on m2Crypto is removed and is replaced with the
   `cryptography` package. This simplifies the install and moves django-ses to
   a more modern cryptography toolkit. If you previously had installed `SWIG`
   or `libssl-dev`, those dependencies are no longer needed for this package.

Deprecations:
 - Django 3.0 and 3.1 are deprecated and support for them has been removed.
 - Python 3.5 and 3.6 are deprecated and support for them has been removed.

Fixes:
 - A hang was removed from the notification verifier by adding a `timeout`
   parameter to the certificate download code. Without this timeout, [it was
   possible](https://github.com/psf/requests/issues/3070) for a broken
   connection to endlessly hang an application.

## Distant Past

See: https://github.com/django-ses/django-ses/releases/
