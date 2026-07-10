from django.contrib import admin

from .models import CompanySettings


@admin.register(CompanySettings)
class CompanySettingsAdmin(admin.ModelAdmin):
    list_display = ("company_name", "primary_color")

    def has_add_permission(self, request):
        # Prevent creating a second row — singleton enforced at the admin UI level too.
        return not CompanySettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def has_module_permission(self, request):
        # Only Super Admins can even see this in the admin sidebar.
        return request.user.is_authenticated and request.user.is_super_admin