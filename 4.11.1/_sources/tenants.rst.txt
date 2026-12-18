SES Tenant Management
=====================

Amazon SES tenants isolate sending resources and reputation for different
customers or business units. To send through a tenant, enable SES API v2 and
set ``AWS_SES_TENANT`` to the tenant name::

    USE_SES_V2 = True
    AWS_SES_TENANT = 'my-tenant-name'

The verified identity and Configuration Set used for the message must be
associated with the tenant in Amazon SES.

Tenant sending requires boto3 and botocore 1.40.0 or newer. When
``AWS_SES_TENANT`` is set, ``SESBackend`` raises ``ValueError`` on creation if
botocore is older than 1.40.0. Installs that do not set ``AWS_SES_TENANT`` are
unaffected.

To select a tenant per message, set ``AWS_SES_TENANT`` to a callable. The
callable receives the same arguments as the
``AWS_SES_CONFIGURATION_SET`` callable::

    def ses_tenant(message, dkim_domain=None, dkim_key=None,
                   dkim_selector=None, dkim_headers=()):
        tenant = 'my-default-tenant'
        # use message and dkim_* to select the tenant
        return tenant

    AWS_SES_TENANT = ses_tenant

If the callable returns ``None`` or an empty string, the message is sent
without a tenant.

To choose the tenant for a single message, set the ``X-SES-TENANT`` header on
it, the same way you would set ``X-SES-CONFIGURATION-SET``::

    EmailMessage(..., headers={'X-SES-TENANT': 'my-tenant-name'}).send()

The header takes precedence over ``AWS_SES_TENANT`` (a callable is not called
for that message) and stays in the raw message. With ``USE_SES_V2 = True`` and
botocore 1.40.0 or newer, its value is also sent as ``TenantName``; otherwise
only the header is submitted.

Tenant selection from the setting uses the SES v2 ``TenantName`` API parameter.
Configuring ``AWS_SES_TENANT`` without ``USE_SES_V2 = True`` raises
``ValueError``.

For more information, see the `AWS SES tenant management documentation`_.

.. _AWS SES tenant management documentation: https://docs.aws.amazon.com/ses/latest/dg/tenants.html
