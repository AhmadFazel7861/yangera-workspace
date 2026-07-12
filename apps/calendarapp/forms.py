from django import forms

from .models import CompanyEvent


class CompanyEventForm(forms.ModelForm):
    class Meta:
        model = CompanyEvent
        fields = ["title", "description", "date"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }