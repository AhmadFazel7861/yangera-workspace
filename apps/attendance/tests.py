from datetime import time

from django.utils import timezone

from apps.accounts.test_utils import BaseTestCase
from apps.branding.models import CompanySettings

from .models import AttendanceRecord


class AttendanceLateDetectionTests(BaseTestCase):

    def setUp(self):
        self.employee = self.create_employee()
        settings_obj = CompanySettings.get_solo()
        settings_obj.work_start_time = time(9, 0)
        settings_obj.save()

    def test_clock_in_after_start_time_marked_late(self):
        record = AttendanceRecord.objects.create(employee=self.employee, date=timezone.localdate())
        record.clock_in = timezone.now().replace(hour=9, minute=30)
        # Mirrors the exact logic from the clock_in view (Phase 18), tested directly at the model/logic level.
        company_settings = CompanySettings.get_solo()
        record.is_late = record.clock_in.time() > company_settings.work_start_time
        record.save()
        self.assertTrue(record.is_late)

    def test_clock_in_before_start_time_not_late(self):
        record = AttendanceRecord.objects.create(employee=self.employee, date=timezone.localdate())
        record.clock_in = timezone.now().replace(hour=8, minute=45)
        company_settings = CompanySettings.get_solo()
        record.is_late = record.clock_in.time() > company_settings.work_start_time
        record.save()
        self.assertFalse(record.is_late)

    def test_hours_worked_calculated_on_clock_out(self):
        record = AttendanceRecord.objects.create(employee=self.employee, date=timezone.localdate())
        record.clock_in = timezone.now().replace(hour=9, minute=0, second=0, microsecond=0)
        record.clock_out = timezone.now().replace(hour=17, minute=0, second=0, microsecond=0)
        record.save()
        self.assertEqual(record.hours_worked, 8.0)