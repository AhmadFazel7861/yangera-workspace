from django import forms

from apps.files.forms import FileUploadForm

from .models import Message


class MessageForm(forms.ModelForm):
    attachment_file = forms.FileField(required=False, widget=forms.FileInput(attrs={"class": "d-none", "id": "chat-file-input"}))
    reply_to_id = forms.IntegerField(required=False, widget=forms.HiddenInput(attrs={"id": "reply-to-id-input"}))

    class Meta:
        model = Message
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(attrs={
                "class": "form-control chat-input",
                "rows": 1,
                "placeholder": "Type a message...",
                "autocomplete": "off",
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get("body") and not cleaned_data.get("attachment_file"):
            raise forms.ValidationError("Message cannot be empty.")
        return cleaned_data