import io
import json
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.content_packs.models import ContentPack
from apps.creative_assets.models import Asset, Poster
from apps.projects.models import Project

from .helpers import image_bytes


def png(size):
    out = io.BytesIO()
    Image.new("RGB", size, (20, 60, 120)).save(out, "PNG")
    return SimpleUploadedFile("poster.png", out.getvalue(), content_type="image/png")


def design(*texts, src=None):
    objects = [{"type": "Rect", "width": 1080, "height": 1080, "fill": "#fff"}]
    objects += [{"type": "Textbox", "text": t, "fontSize": 90 - i * 30, "scaleY": 1} for i, t in enumerate(texts)]
    if src:
        objects.append({"type": "Image", "src": src})
    return json.dumps({"version": "6.9.1", "objects": objects})


class DesignStudioTests(TestCase):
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
            stage=ContentPack.Stage.DONE, facts=[{"key": "business_name", "value": "Mama Neema Catering"}])
        self.save_url = reverse("creative_assets:design_save", args=[self.project.pk])
        self.client.force_login(self.user)

    def save(self, **data):
        fields = {"format": "square", "design": design("Karibu Mama Neema", "Chakula cha harusi"),
                  "picture": png((1080, 1080))}
        fields.update(data)
        return self.client.post(self.save_url, fields)

    def test_new_design_page_and_pack_link(self):
        url = reverse("creative_assets:design_new", args=[self.project.pk]) + f"?pack={self.pack.pk}&format=feed"
        page = self.client.get(url)
        self.assertContains(page, "Poster studio")
        self.assertContains(page, "fabric-6.9.1.min.js")
        self.assertContains(page, 'id="ds-sheet-close"')  # phones close a tool sheet with it (DEC-040)
        self.assertEqual(page.context["data"]["format"], "feed")
        self.assertEqual(page.context["data"]["packId"], self.pack.pk)
        self.save(pack=self.pack.pk)
        self.assertContains(self.client.get(self.pack.get_absolute_url()), "Design a new poster")

    def test_saving_a_new_design_makes_a_poster_in_the_pack(self):
        response = self.save(pack=self.pack.pk)
        self.assertEqual(response.status_code, 200, response.content)
        poster = Poster.objects.get(pk=response.json()["id"])
        self.assertEqual((poster.width, poster.height, poster.format), (1080, 1080, "square"))
        self.assertEqual(poster.headline, "Karibu Mama Neema")
        self.assertEqual(poster.subtext, "Chakula cha harusi")
        self.assertTrue(poster.design["objects"])
        with poster.file.open("rb") as handle:
            self.assertEqual(Image.open(handle).format, "JPEG")
        self.assertTrue(self.pack.posters.filter(pk=poster.pk).exists())
        edit = self.client.get(response.json()["editUrl"])
        self.assertEqual(edit.context["data"]["design"]["objects"], poster.design["objects"])

    def test_saving_again_replaces_the_picture(self):
        poster_id = self.save().json()["id"]
        old = Poster.objects.get(pk=poster_id).file.name
        response = self.save(poster=poster_id, format="portrait", design=design("Status"), picture=png((1080, 1920)))
        self.assertEqual(response.status_code, 200, response.content)
        poster = Poster.objects.get(pk=poster_id)
        self.assertEqual((poster.format, poster.height, poster.headline), ("portrait", 1920, "Status"))
        self.assertFalse(poster.file.storage.exists(old))

    def test_unsupported_claim_is_flagged(self):
        response = self.save(design=design("Punguzo la 50% leo tu"))
        self.assertGreaterEqual(response.json()["flags"], 1)

    def test_bad_saves_are_refused(self):
        cases = [
            {"picture": png((800, 800))},
            {"format": "poster"},
            {"design": "not json"},
            {"design": json.dumps({"objects": "x"})},
            {"design": design("Hi", src="https://evil.example/pixel.png")},
            {"design": design("Hi", src="/projects/999/media/images/1/full/")},
            {"picture": SimpleUploadedFile("x.png", b"not an image", content_type="image/png")},
        ]
        for case in cases:
            with self.subTest(case=list(case)):
                self.assertEqual(self.save(**case).status_code, 400)
        self.assertFalse(Poster.objects.exists())

    def test_own_library_pictures_are_allowed(self):
        src = f"http://testserver/projects/{self.project.pk}/media/images/1/full/"
        response = self.save(design=design("Hi", src=src))
        self.assertEqual(response.status_code, 200, response.content)
        poster = Poster.objects.get(pk=response.json()["id"])
        self.assertEqual(poster.design["objects"][-1]["src"], f"/projects/{self.project.pk}/media/images/1/full/")

    def test_upload_needs_rights_and_adds_to_library(self):
        url = reverse("creative_assets:design_upload", args=[self.project.pk])
        photo = SimpleUploadedFile("pilau.jpg", image_bytes("JPEG", size=(900, 700)), content_type="image/jpeg")
        self.assertEqual(self.client.post(url, {"image": photo}).status_code, 400)
        photo.seek(0)
        body = self.client.post(url, {"image": photo, "rights": "on", "kind": "logo"}).json()
        asset = Asset.objects.get(pk=body["id"])
        self.assertEqual((asset.kind, asset.rights_confirmed), ("logo", True))
        photo.seek(0)
        self.assertEqual(self.client.post(url, {"image": photo, "rights": "on"}).json()["id"], asset.pk)

    def test_only_the_owner(self):
        poster_id = self.save().json()["id"]
        other = get_user_model().objects.create_user("juma", password="x-long-pass-2")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("creative_assets:design_edit", args=[self.project.pk, poster_id])).status_code, 404)
        self.assertEqual(self.client.get(reverse("creative_assets:design_new", args=[self.project.pk])).status_code, 404)
        self.assertEqual(self.save().status_code, 404)
        self.assertEqual(self.client.post(reverse("creative_assets:design_upload", args=[self.project.pk])).status_code, 404)
