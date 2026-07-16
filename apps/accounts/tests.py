from django.urls import reverse

from .test_utils import BaseTestCase


class RoleBasedAccessTests(BaseTestCase):
    """
    Verifies that role_required and RoleRequiredMixin actually enforce
    what they claim to — the foundation every other permission check
    in the app depends on.
    """

    def test_employee_cannot_access_employee_directory(self):
        employee = self.create_employee()
        self.login_as(employee)
        response = self.client.get(reverse("employee_list"))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_employee_directory(self):
        admin = self.create_admin()
        self.login_as(admin)
        response = self.client.get(reverse("employee_list"))
        self.assertEqual(response.status_code, 200)

    def test_manager_cannot_access_admin_panel(self):
        manager = self.create_manager()
        self.login_as(manager)
        response = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_super_admin_can_access_admin_panel(self):
        super_admin = self.create_super_admin()
        self.login_as(super_admin)
        response = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_user_redirected_to_login(self):
        response = self.client.get(reverse("dashboard_home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_employee_forced_to_change_password_on_first_login(self):
        employee = self.create_employee()
        employee.must_change_password = True
        employee.save()

        self.login_as(employee)
        response = self.client.get(reverse("dashboard_home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("force-password-change", response.url)