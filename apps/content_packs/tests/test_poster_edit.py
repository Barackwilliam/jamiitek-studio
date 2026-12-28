import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.content_packs.models import ContentPack
from apps.content_packs.pipeline import redraw_poster
from apps.creative_assets.models import Poster
from apps.creative_assets.tests.helpers import image_bytes
from apps.projects.models import Project


class PosterEditTests(TestCase):
    def setUp(self):
        media_root = tempfile.mkdtemp()
        media = override_settings(MEDIA_ROOT=media_root)
        media.enable()
        self.addCleanup(media.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
        self.user = get_user_model().objects.create_user("neema", password="x-long-pass-1")
        self.project = Project.objects.create(owner=self.user, name="Mama Neema")
        self.pack = ContentPack.objects.create(
            project=self.project, language="sw", consent=True, status=ContentPack.Status.COMPLETED,
            stage=ContentPack.Stage.DONE,
            facts=[{"key": "business_name", "value": "Mama Neema Catering"},
                   {"key": "phone", "value": "0712 345 678"}])
        self.poster = Poster(project=self.project, format=Poster.Format.FEED, headline="Karibu",
                             brand_color="#0b6e4f", width=1, height=1)
        redraw_poster(self.pack, self.poster)
        self.pack.posters.add(self.poster)
        self.url = reverse("content_packs:poster_edit", args=[self.project.pk, self.pack.pk, self.poster.pk])
        self.client.force_login(self.user)

    def size(self, poster):
        poster.refresh_from_db()
        with poster.file.open("rb") as handle:
            return Image.open(io.BytesIO(handle.read())).size

    def form(self, **changes):
        data = {"layout": "spotlight", "format": "feed", "headline": "Karibu", "subtext": "",
                "call_to_action": "", "brand_color": "#0b6e4f", "background": ""}
        data.update(changes)
        return data

    def test_page_shows_editor_and_pack_page_links_to_it(self):
        self.assertContains(self.client.get(self.url), "Save and redraw")
        self.assertContains(self.client.get(self.pack.get_absolute_url()), self.url)

    def test_saving_redraws_with_new_words_design_and_size(self):
        old_file = self.poster.file.name
        response = self.client.post(self.url, self.form(
            headline="Chakula cha harusi", subtext="Dar es Salaam", call_to_action="Piga 0712 345 678",
            layout="story", format="portrait", brand_color="#AA3300"))
        self.assertRedirects(response, self.url)
        self.poster.refresh_from_db()
        self.assertEqual((self.poster.headline, self.poster.layout, self.poster.format, self.poster.brand_color),
                         ("Chakula cha harusi", "story", "portrait", "#aa3300"))
        self.assertNotEqual(self.poster.file.name, old_file)
        self.assertFalse(self.poster.file.storage.exists(old_file))
        self.assertEqual(self.size(self.poster), (1080, 1920))
        self.assertEqual(self.poster.flags, [])

    def test_unsupported_claim_is_flagged(self):
        self.client.post(self.url, self.form(headline="Punguzo la 50% leo"))
        self.poster.refresh_from_db()
        self.assertTrue(self.poster.flags)
        self.assertContains(self.client.get(self.url), "Check text")

    def test_uploaded_photo_needs_rights_and_is_used(self):
        photo = SimpleUploadedFile("pilau.jpg", image_bytes("JPEG", size=(900, 700)), content_type="image/jpeg")
        response = self.client.post(self.url, self.form(new_photo=photo))
        self.assertContains(response, "Tick the box to confirm you may use this photo.")
        self.poster.refresh_from_db()
        self.assertIsNone(self.poster.background)

        photo.seek(0)
        self.client.post(self.url, self.form(new_photo=photo, photo_rights="on"))
        self.poster.refresh_from_db()
        self.assertIsNotNone(self.poster.background)
        self.assertTrue(self.poster.background.rights_confirmed)
        self.assertEqual(self.project.assets.count(), 1)

    def test_bad_input_is_refused(self):
        response = self.client.post(self.url, self.form(headline="", brand_color="red", layout="nope"))
        self.assertEqual(response.status_code, 200)
        self.poster.refresh_from_db()
        self.assertEqual(self.poster.headline, "Karibu")

    def test_only_the_owner_can_edit(self):
        other = get_user_model().objects.create_user("juma", password="x-long-pass-2")
        self.client.force_login(other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, self.form(headline="Hacked")).status_code, 404)

    def test_poster_from_another_pack_is_not_editable_here(self):
        stray = Poster(project=self.project, format=Poster.Format.SQUARE, headline="Other", width=1, height=1)
        redraw_poster(self.pack, stray)
        url = reverse("content_packs:poster_edit", args=[self.project.pk, self.pack.pk, stray.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
