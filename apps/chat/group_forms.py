from django import forms

from apps.accounts.models import CustomUser
from apps.accounts.validators import validate_avatar_extension, validate_avatar_size

from .models import GroupChat, GroupMessage


class GroupChatCreateForm(forms.ModelForm):
    members = forms.ModelMultipleChoiceField(
        queryset=CustomUser.objects.filter(is_active_employee=True),
        widget=forms.SelectMultiple(attrs={"class": "form-select", "size": "8"}),
        required=True,
        help_text="Hold Ctrl (or Cmd on Mac) to select multiple people.",
    )

    class Meta:
        model = GroupChat
        fields = ["name", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Marketing Team"}),
            "description": forms.TextInput(attrs={"class": "form-control", "placeholder": "Optional short description"}),
        }


class GroupMessageForm(forms.ModelForm):
    attachment_file = forms.FileField(required=False, widget=forms.FileInput(attrs={"class": "d-none", "id": "chat-file-input"}))
    reply_to_id = forms.IntegerField(required=False, widget=forms.HiddenInput(attrs={"id": "reply-to-id-input"}))

    class Meta:
        model = GroupMessage
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(attrs={
                "class": "form-control chat-input",
                "rows": 1,
                "placeholder": "Message the group...",
                "autocomplete": "off",
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get("body") and not cleaned_data.get("attachment_file"):
            raise forms.ValidationError("Message cannot be empty.")
        return cleaned_data


class GroupChatEditForm(forms.ModelForm):
    avatar = forms.ImageField(
        required=False,
        validators=[validate_avatar_extension, validate_avatar_size],
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
        help_text="Max 3MB. JPG, PNG, or WEBP.",
    )

    class Meta:
        model = GroupChat
        fields = ["name", "description", "avatar"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.TextInput(attrs={"class": "form-control", "placeholder": "Optional short description"}),
        }