from django import forms

from apps.accounts.models import CustomUser

from .models import Note


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["title", "content", "color", "is_pinned"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Title (optional)"}),
            "content": forms.Textarea(attrs={"class": "form-control", "rows": 6, "placeholder": "Write your note..."}),
            "color": forms.Select(attrs={"class": "form-select form-select-sm"}),
            "is_pinned": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class ShareNoteForm(forms.Form):
    user = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(is_active_employee=True),
        widget=forms.Select(attrs={"class": "form-select"}),
    )