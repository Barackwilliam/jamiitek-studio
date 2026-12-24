from datetime import timedelta

import secrets

from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.core import ratelimit

LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_LIMIT_PER_USERNAME = 5
LOGIN_LIMIT_PER_IP = 20

LOCKED_MESSAGE = _("Too many failed attempts. Please wait 15 minutes and try again.")


class MarkInvalidMixin:
    """Marks fields with errors for screen readers (aria-invalid) and links
    them to their message, so custom form markup stays accessible."""

    def full_clean(self):
        super().full_clean()
        for name in self.errors:
            if name in self.fields:
                field_id = self[name].id_for_label
                self.fields[name].widget.attrs.update(
                    {"aria-invalid": "true", "aria-describedby": f"{field_id}_error"})


class RateLimitedAuthenticationForm(MarkInvalidMixin, AuthenticationForm):
    """Blocks password guessing per username and per IP address.

    The message is the same whether or not the username exists, so it
    does not reveal which accounts exist.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = _("Email or username")
        self.fields["username"].widget.attrs.update(
            {"autocomplete": "username", "inputmode": "email", "placeholder": _("you@business.co.tz"),
             "autocapitalize": "none", "spellcheck": "false"})
        self.fields["password"].widget.attrs.update(
            {"autocomplete": "current-password", "placeholder": _("Your password")})

    def clean(self):
        username = (self.data.get("username") or "").strip()
        if "@" in username:
            # People sign up with their email; log them in with it too. An
            # unknown email falls through and fails like a wrong password.
            match = get_user_model().objects.filter(email__iexact=username).order_by("pk").first()
            if match is not None:
                self.cleaned_data["username"] = match.get_username()
        ip = ratelimit.client_ip(self.request) if self.request else "unknown"
        if (ratelimit.is_limited("login-user", username, LOGIN_LIMIT_PER_USERNAME, LOGIN_WINDOW)
                or ratelimit.is_limited("login-ip", ip, LOGIN_LIMIT_PER_IP, LOGIN_WINDOW)):
            raise forms.ValidationError(LOCKED_MESSAGE, code="rate_limited")
        try:
            cleaned = super().clean()
        except forms.ValidationError:
            ratelimit.record("login-user", username)
            ratelimit.record("login-ip", ip)
            raise
        ratelimit.clear("login-user", username)
        return cleaned


class SignupForm(MarkInvalidMixin, forms.Form):
    """A short sign-up: name, email and one password (DEC-028).

    The email becomes the username where it can, so people log in with the
    address they know. Django's password rules still apply; the page shows
    them as short live checks instead of a paragraph.
    """

    name = forms.CharField(
        label=_("Your name"), max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "name", "placeholder": _("Neema Mushi")}),
    )
    email = forms.EmailField(
        label=_("Email"), max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": _("you@business.co.tz"),
                                       "autocapitalize": "none", "spellcheck": "false"}),
    )
    password = forms.CharField(
        label=_("Password"), strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password",
                                          "placeholder": _("At least 8 characters"),
                                          "minlength": "8"}),
    )

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        if not name:
            raise ValidationError(_("Enter your name."), code="required")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise ValidationError(
                _("An account with this email already exists. Log in instead."), code="email_taken")
        return email

    def _username_for(self, email):
        User = get_user_model()
        try:
            UnicodeUsernameValidator()(email)
            if len(email) <= 150 and not User.objects.filter(username__iexact=email).exists():
                return email
        except ValidationError:
            pass
        base = email.split("@")[0][:100] or "user"
        try:
            UnicodeUsernameValidator()(base)
        except ValidationError:
            base = "user"
        return f"{base}-{secrets.token_hex(3)}"

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        email = cleaned.get("email")
        if password and email:
            first, _sep, last = cleaned.get("name", "").partition(" ")
            probe = get_user_model()(username=email, email=email, first_name=first, last_name=last)
            try:
                password_validation.validate_password(password, probe)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned

    def save(self):
        first, _sep, last = self.cleaned_data["name"].partition(" ")
        email = self.cleaned_data["email"]
        return get_user_model().objects.create_user(
            username=self._username_for(email), email=email, password=self.cleaned_data["password"],
            first_name=first[:150], last_name=last[:150],
        )
