from django.utils import timezone

from .models import CompanySettings


class TimezoneMiddleware:
    """Activates the company's configured timezone for every request,
    so localtime-based features (Attendance late detection, Daily
    Report reminders, displayed timestamps) reflect the real company
    timezone instead of the server's default UTC."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tz_name = CompanySettings.get_solo().timezone_name
        try:
            timezone.activate(tz_name)
        except Exception:
            timezone.deactivate()  # fall back to default TIME_ZONE if the stored value is invalid
        return self.get_response(request)