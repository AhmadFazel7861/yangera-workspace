from django import forms

from apps.accounts.models import CustomUser

from .models import PerformanceReview, ReviewCycle


class ReviewCycleForm(forms.ModelForm):
    class Meta:
        model = ReviewCycle
        fields = ["name", "start_date", "end_date", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Q3 2026"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


RATING_WIDGET = forms.Select(attrs={"class": "form-select"})


class PerformanceReviewForm(forms.ModelForm):
    class Meta:
        model = PerformanceReview
        fields = [
            "employee", "quality_of_work", "communication", "reliability", "teamwork",
            "strengths", "areas_for_improvement", "manager_comments",
        ]
        widgets = {
            "employee": forms.Select(attrs={"class": "form-select"}),
            "quality_of_work": RATING_WIDGET,
            "communication": RATING_WIDGET,
            "reliability": RATING_WIDGET,
            "teamwork": RATING_WIDGET,
            "strengths": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "areas_for_improvement": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "manager_comments": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = CustomUser.objects.filter(is_active_employee=True)