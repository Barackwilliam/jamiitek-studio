from django import forms
from django.utils.translation import gettext_lazy as _

from .models import ContentPack


class StartPackForm(forms.Form):
    language = forms.ChoiceField(
        label=_("Language of your posts"), choices=ContentPack.Language.choices,
        initial=ContentPack.Language.SWAHILI,
    )
    consent = forms.BooleanField(
        label=_("This is my business, and I may use its website's text and photos in my marketing."),
        required=True,
        error_messages={"required": _("Tick the box to confirm this is your business.")},
    )

