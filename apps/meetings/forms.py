from django import forms

from apps.accounts.models import CustomUser

from .models import Meeting


class MeetingCreateForm(forms.ModelForm):
    participants = forms.ModelMultipleChoiceField(
        queryset=CustomUser.objects.filter(is_active_employee=True),
        widget=forms.SelectMultiple(attrs={"class": "form-select", "size": "8"}),
        required=True,
    )

    class Meta:
        model = Meeting
        fields = ["title", "participants", "project", "scheduled_for"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "project": forms.Select(attrs={"class": "form-select"}),
            "scheduled_for": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["project"].required = False
        self.fields["scheduled_for"].required = False