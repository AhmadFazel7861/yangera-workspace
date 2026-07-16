from django import forms

from .models import CompanySettings


class CompanySettingsForm(forms.ModelForm):
    class Meta:
        model = CompanySettings
        fields = ["company_name", "logo", "favicon", "primary_color", "work_start_time", "timezone_name", "session_timeout_minutes"]
        widgets = {
            "company_name": forms.TextInput(attrs={"class": "form-control"}),
            "logo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "favicon": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "primary_color": forms.TextInput(attrs={"class": "form-control", "type": "color", "style": "height: 45px;"}),
            "work_start_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "timezone_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Asia/Kabul"}),
            "session_timeout_minutes": forms.NumberInput(attrs={"class": "form-control", "min": "5", "max": "240"}),
        }