from django import forms
from django.conf import settings
from django.utils.translation import gettext_lazy as _

from apps.creative_assets.images import InvalidImage, process_image
from apps.creative_assets.models import Asset, Poster
from apps.creative_assets.posters import HEX_COLOR

from .models import ContentPack
from .writing import POSTER_LIMITS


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


LAYOUT_CHOICES = [
    ("spotlight", _("Spotlight: framed photo, big headline")),
    ("split", _("Split: headline beside a round photo")),
    ("story", _("Story: full photo with a glass panel")),
]
FORMAT_CHOICES = [
    (Poster.Format.FEED, _("Feed 4:5")),
    (Poster.Format.SQUARE, _("Square 1:1")),
    (Poster.Format.PORTRAIT, _("Status 9:16")),
]


class PackPosterForm(forms.ModelForm):
    """Edit one pack poster: words, layout, size, colour and photo (DEC-035)."""

    layout = forms.ChoiceField(label=_("Design"), choices=LAYOUT_CHOICES, widget=forms.RadioSelect)
    format = forms.ChoiceField(label=_("Size"), choices=FORMAT_CHOICES, widget=forms.RadioSelect)
    new_photo = forms.FileField(label=_("Or upload a new photo"), required=False,
                                help_text=_("JPEG, PNG, WebP or GIF, up to 8 MB."))
    photo_rights = forms.BooleanField(
        label=_("I own this photo or have permission to use it in advertising."), required=False)

    class Meta:
        model = Poster
        fields = ["layout", "format", "headline", "subtext", "call_to_action", "brand_color", "background"]
        labels = {"headline": _("Headline"), "subtext": _("Supporting text"),
                  "call_to_action": _("Button text"), "brand_color": _("Colour"), "background": _("Photo")}
        widgets = {"brand_color": forms.TextInput(attrs={"type": "color"}), "background": forms.RadioSelect,
                   "subtext": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        self.project = project
        self.processed = None
        if not self.initial.get("layout"):
            self.initial["layout"] = {"feed": "spotlight", "square": "split", "portrait": "story"}.get(
                self.instance.format, "spotlight")
        photos = project.assets.filter(rights_confirmed=True, kind=Asset.Kind.IMAGE)
        self.fields["background"].queryset = photos
        self.fields["background"].required = False
        self.fields["background"].empty_label = _("No photo")
        for name, limit in POSTER_LIMITS.items():
            self.fields[name].max_length = limit
            self.fields[name].widget.attrs["maxlength"] = limit
        self.fields["subtext"].required = False
        self.fields["call_to_action"].required = False

    def clean_brand_color(self):
        value = self.cleaned_data["brand_color"].lower()
        if not HEX_COLOR.match(value):
            raise forms.ValidationError(_("Choose a colour such as #0b6e4f."))
        return value

    def clean_new_photo(self):
        upload = self.cleaned_data.get("new_photo")
        if not upload:
            return upload
        if upload.size > settings.MAX_IMAGE_BYTES:
            raise forms.ValidationError(
                _("The image is larger than %(mb)d MB."), params={"mb": settings.MAX_IMAGE_BYTES // (1024 * 1024)})
        try:
            self.processed = process_image(upload.read(), settings.MAX_IMAGE_BYTES)
        except InvalidImage as exc:
            raise forms.ValidationError(exc.message) from exc
        return upload

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("new_photo") and not cleaned.get("photo_rights"):
            self.add_error("photo_rights", _("Tick the box to confirm you may use this photo."))
        return cleaned

    def save_photo(self):
        """Add an uploaded photo to the project library and use it on the poster."""
        if not self.processed:
            return
        import hashlib
        digest = hashlib.sha256(self.processed.content).hexdigest()
        asset = self.project.assets.filter(sha256=digest).first() or Asset.create_from_processed(
            project=self.project, processed=self.processed, origin=Asset.Origin.UPLOAD, kind=Asset.Kind.IMAGE,
            original_name=self.cleaned_data["new_photo"].name[:200], rights_confirmed=True)
        if not asset.rights_confirmed:
            asset.rights_confirmed = True
            asset.save(update_fields=["rights_confirmed"])
        self.instance.background = asset
