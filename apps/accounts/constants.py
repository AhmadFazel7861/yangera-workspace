from .models import CustomUser

# Reusable role groupings, so views/templates across the whole
# platform don't repeat raw role lists everywhere.

SUPER_ADMIN_ONLY = [CustomUser.Role.SUPER_ADMIN]

ADMIN_ROLES = [
    CustomUser.Role.SUPER_ADMIN,
    CustomUser.Role.ADMIN,
]

MANAGEMENT_ROLES = [
    CustomUser.Role.SUPER_ADMIN,
    CustomUser.Role.ADMIN,
    CustomUser.Role.MANAGER,
]

ALL_ROLES = [choice[0] for choice in CustomUser.Role.choices]