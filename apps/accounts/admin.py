from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ("username", "email", "first_name", "last_name", "role", "is_active_employee", "is_active")
    list_filter = ("role", "is_active_employee", "is_active", "is_staff")

    fieldsets = UserAdmin.fieldsets + (
        ("Yangera Workspace Info", {"fields": ("role", "phone_number", "is_active_employee")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Yangera Workspace Info", {"fields": ("role", "phone_number", "is_active_employee")}),
    )


admin.site.register(CustomUser, CustomUserAdmin)