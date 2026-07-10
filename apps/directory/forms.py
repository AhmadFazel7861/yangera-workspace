import secrets
import string

from django import forms

from apps.accounts.models import CustomUser, UserProfile


def generate_temp_password(length=10):
    """Generates a random, secure temporary password for new employees."""
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


class EmployeeCreateForm(forms.ModelForm):
    """
    Used by Admins/Super Admins to create a new employee account.
    Password is NOT collected here — it's auto-generated and emailed,
    since the employee will be forced to set their own on first login.
    """

    job_title = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    department = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))

    class Meta:
        model = CustomUser
        fields = ["username", "first_name", "last_name", "email", "phone_number", "role"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        temp_password = generate_temp_password()
        user.set_password(temp_password)
        user.must_change_password = True
        if commit:
            user.save()
            profile = user.profile  # auto-created by the Phase 6 signal
            profile.job_title = self.cleaned_data.get("job_title", "")
            profile.department = self.cleaned_data.get("department", "")
            profile.save()
        # Stash the plaintext temp password on the instance so the view
        # can email it — it is NEVER saved to the database in plaintext.
        user._temp_password = temp_password
        return user


class EmployeeUpdateForm(forms.ModelForm):
    """Used by Admins/Super Admins to edit an existing employee's role/status."""

    job_title = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    department = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))

    class Meta:
        model = CustomUser
        fields = ["first_name", "last_name", "email", "phone_number", "role", "is_active_employee"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active_employee": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }