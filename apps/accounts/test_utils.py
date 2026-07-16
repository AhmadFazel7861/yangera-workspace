from django.test import TestCase

from apps.accounts.models import CustomUser


class BaseTestCase(TestCase):
    """
    Shared base class for tests across the project. Provides quick
    helper methods to create users of each role, avoiding repetitive
    setup code in every individual test file.
    """

    def create_user(self, username, role=CustomUser.Role.EMPLOYEE, **kwargs):
        user = CustomUser.objects.create_user(
            username=username,
            password="testpass123",
            role=role,
            is_active_employee=True,
            **kwargs,
        )
        return user

    def create_super_admin(self, username="test_superadmin"):
        return self.create_user(username, role=CustomUser.Role.SUPER_ADMIN)

    def create_admin(self, username="test_admin"):
        return self.create_user(username, role=CustomUser.Role.ADMIN)

    def create_manager(self, username="test_manager"):
        return self.create_user(username, role=CustomUser.Role.MANAGER)

    def create_employee(self, username="test_employee"):
        return self.create_user(username, role=CustomUser.Role.EMPLOYEE)

    def login_as(self, user):
        self.client.login(username=user.username, password="testpass123")