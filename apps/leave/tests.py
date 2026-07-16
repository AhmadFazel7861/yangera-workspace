from django.utils import timezone

from apps.accounts.test_utils import BaseTestCase

from .models import LeaveBalance, LeaveRequest, LeaveType


class LeaveBalanceTests(BaseTestCase):

    def setUp(self):
        self.employee = self.create_employee()
        self.leave_type = LeaveType.objects.create(name="Annual Leave", default_annual_days=20)
        self.balance = LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.leave_type, year=timezone.now().year, allocated_days=20
        )

    def test_remaining_days_full_when_no_requests(self):
        self.assertEqual(self.balance.remaining_days, 20)

    def test_remaining_days_reduced_by_approved_request(self):
        LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timezone.timedelta(days=2),  # 3-day request
            status=LeaveRequest.Status.APPROVED,
        )
        self.assertEqual(self.balance.remaining_days, 17)

    def test_remaining_days_unaffected_by_pending_request(self):
        LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timezone.timedelta(days=2),
            status=LeaveRequest.Status.PENDING,
        )
        self.assertEqual(self.balance.remaining_days, 20)

    def test_remaining_days_unaffected_by_rejected_request(self):
        LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timezone.timedelta(days=2),
            status=LeaveRequest.Status.REJECTED,
        )
        self.assertEqual(self.balance.remaining_days, 20)