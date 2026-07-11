from django import forms

from .models import FileUpload, Folder


class FolderCreateForm(forms.ModelForm):
    class Meta:
        model = Folder
        fields = ["name", "is_company_wide"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "New folder name"}),
            "is_company_wide": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class FileUploadForm(forms.ModelForm):
    class Meta:
        model = FileUpload
        fields = ["file"]
        widgets = {
            "file": forms.ClearableFileInput(attrs={"class": "form-control", "multiple": False}),
        }