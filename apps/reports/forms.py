from django import forms

from apps.tasks.models import Task

from .models import DailyReport


class DailyReportForm(forms.ModelForm):
    class Meta:
        model = DailyReport
        fields = ["summary", "blockers", "tasks_worked_on"]
        widgets = {
            "summary": forms.Textarea(attrs={"class": "form-control", "rows": 5, "placeholder": "What did you work on today?"}),
            "blockers": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Anything blocking you? (optional)"}),
            "tasks_worked_on": forms.SelectMultiple(attrs={"class": "form-select", "size": "6"}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields["tasks_worked_on"].queryset = Task.objects.filter(assigned_to=user)
        self.fields["tasks_worked_on"].required = False