from django import forms

from .models import Message


class MessageForm(forms.ModelForm):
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