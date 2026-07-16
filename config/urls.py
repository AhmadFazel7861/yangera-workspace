from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("branding/", include("apps.branding.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("directory/", include("apps.directory.urls")),
    path("chat/", include("apps.chat.urls")),
    path("files/", include("apps.files.urls")),
    path("tasks/", include("apps.tasks.urls")),
    path("projects/", include("apps.projects.urls")),
    path("attendance/", include("apps.attendance.urls")),
    path("leave/", include("apps.leave.urls")),
    path("calendar/", include("apps.calendarapp.urls")),
    path("reports/", include("apps.reports.urls")),
    path("performance/", include("apps.performance.urls")),
    path("wiki/", include("apps.wiki.urls")),
    path("notes/", include("apps.notes.urls")),
    path("search/", include("apps.search.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("meetings/", include("apps.meetings.urls")),
    path("admin-panel/", include("apps.adminpanel.urls")),
    path("logs/", include("apps.activitylog.urls")),
    path("time/", include("apps.timetracker.urls")),
    path("backups/", include("apps.backup.urls")),
    path("", include("apps.dashboard.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    import debug_toolbar
    urlpatterns += [path("__debug__/", include(debug_toolbar.urls))]