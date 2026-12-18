SES Sending Stats
=================

Django SES comes with two ways of viewing sending statistics.

The first one is a simple read-only report on your 24 hour sending quota,
verified email addresses and bi-weekly sending statistics.

To enable the dashboard to retrieve data from AWS, you need to update the IAM policy by adding the following actions::

    {
        "Effect": "Allow",
        "Action": [
            "ses:ListVerifiedEmailAddresses",
            "ses:GetSendStatistics"
        ],
        "Resource": "*"
    }

To generate and view SES sending statistics reports, include, update
``INSTALLED_APPS``::

    INSTALLED_APPS = (
        # ...
        'django.contrib.admin',
        'django_ses',
        # ...
    )

... and ``urls.py``::

    from django.urls import include, path

    urlpatterns += [path('admin/django-ses/', include('django_ses.urls'))]

*Optional enhancements to stats:*

Override the dashboard view
---------------------------
You can override the Dashboard view, for example, to add more context data::

    class CustomSESDashboardView(DashboardView):
        def get_context_data(self, **kwargs):
            context = super().get_context_data(**kwargs)
            context.update(**admin.site.each_context(self.request))
            return context

Then update your urls::

    urlpatterns += path('admin/django-ses/', CustomSESDashboardView.as_view(), name='django_ses_stats'),


Link the dashboard from the admin
---------------------------------
You can use adminplus for this (https://github.com/jsocol/django-adminplus)::

    from django_ses.views import DashboardView
    admin.site.register_view('django-ses', DashboardView.as_view(), 'Django SES Stats')



Store daily stats
-----------------
If you need to keep send statistics around for longer than two weeks,
django-ses also comes with a model that lets you store these. To use this
feature you'll need to run::

    python manage.py migrate

To collect the statistics, run the ``get_ses_statistics`` management command
(refer to :doc:`management-commands` for details). After running this command the statistics
will be viewable via ``/admin/django_ses/``.
