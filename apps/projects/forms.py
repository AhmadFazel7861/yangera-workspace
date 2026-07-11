from django import forms

from apps.accounts.models import CustomUser

from .models import Project


class ProjectForm(forms.ModelForm):
    members = forms.ModelMultipleChoiceField(
        queryset=CustomUser.objects.filter(is_active_employee=True),
        widget=forms.SelectMultiple(attrs={"class": "form-select", "size": "8"}),
        required=False,
        help_text="Hold Ctrl (or Cmd on Mac) to select multiple people.",
    )

    class Meta:
        model = Project
        fields = ["name", "description", "status", "start_date", "end_date", "members"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }