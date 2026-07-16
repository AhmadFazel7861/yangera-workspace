from django.urls import reverse

from apps.accounts.test_utils import BaseTestCase

from .models import LeaveRequest, LeaveType


class LeaveApprovalFlowTests(BaseTestCase):

    def setUp(self):
        self.employee = self.create_employee()
        self.manager = self.create_manager()
        self.leave_type = LeaveType.objects.create(name="Annual Leave", default_annual_days=20)
        self.leave_request = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date="2026-08-01",
            end_date="2026-08-03",
            status=LeaveRequest.Status.PENDING,
        )

    def test_manager_can_approve_leave_request(self):
        self.login_as(self.manager)
        response = self.client.post(
            reverse("review_leave_request", args=[self.leave_request.id]),
            {"action": "approve", "review_note": "Approved, enjoy!"},
        )
        self.assertEqual(response.status_code, 302)

        self.leave_request.refresh_from_db()
        self.assertEqual(self.leave_request.status, LeaveRequest.Status.APPROVED)
        self.assertEqual(self.leave_request.reviewed_by, self.manager)

    def test_employee_cannot_approve_their_own_leave_request(self):
        self.login_as(self.employee)
        response = self.client.post(
            reverse("review_leave_request", args=[self.leave_request.id]),
            {"action": "approve", "review_note": ""},
        )
        self.assertEqual(response.status_code, 403)

        self.leave_request.refresh_from_db()
        self.assertEqual(self.leave_request.status, LeaveRequest.Status.PENDING)