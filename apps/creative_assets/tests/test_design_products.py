"""Flyers, business cards, business profile and event cards, and the "what do you want to create?" page (DEC-038)."""

import io
import json
import shutil
import tempfile
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.business_profiles.models import BusinessProfile, FactKey, ProfileFact
from apps.creative_assets.forms import PosterForm
from apps.creative_assets.models import ImageImportJob, Poster
from apps.projects.models import Project
from apps.website_analyzer.models import WebsiteAnalysis


def png(size):
    out = io.BytesIO()
    Image.new("RGB", size, (20, 60, 120)).save(out, "PNG")
    return SimpleUploadedFile("poster.png", out.getvalue(), content_type="image/png")


def page(*texts, src=None, height=1080):
    objects = [{"type": "Rect", "width": 1080, "height": height, "fill": "#fff"}]
    objects += [{"type": "Textbox", "text": t, "fontSize": 90 - i * 20, "scaleY": 1} for i, t in enumerate(texts)]
    if src:
        objects.append({"type": "Image", "src": src})
    return {"version": "6.9.1", "objects": objects}


class StudioCase(TestCase):
    def setUp(self):
        media_root = tempfile.mkdtemp()
        media = override_settings(MEDIA_ROOT=media_root)
        media.enable()
        self.addCleanup(media.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
        self.user = get_user_model().objects.create_user("asha", password="x-long-pass-1")
        self.project = Project.objects.create(owner=self.user, name="Asha Salon", business_name="Asha Salon",
                                              business_details="Saluni ya kisasa Sinza.")
        self.client.force_login(self.user)
        self.save_url = reverse("creative_assets:design_save", args=[self.project.pk])

    def new_url(self, **params):
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return reverse("creative_assets:design_new", args=[self.project.pk]) + (f"?{query}" if query else "")

    def save(self, kind, fmt, design, size):
        return self.client.post(self.save_url, {"kind": kind, "format": fmt, "design": json.dumps(design),
                                                "picture": png(size)})


class ChooserTests(StudioCase):
    def test_chooser_lists_every_product(self):
        response = self.client.get(reverse("creative_assets:create", args=[self.project.pk]))
        self.assertContains(response, "What do you want to create?")
        for value in ("poster:feed", "flyer:a5", "flyer:a4", "card:card", "profile:a4", "event:invite", "event:portrait"):
            self.assertContains(response, f'value="{value}"')
        self.assertContains(response, "Quick pack")

    def test_pick_opens_the_right_studio(self):
        url = reverse("creative_assets:create", args=[self.project.pk])
        response = self.client.post(url, {"pick": "card:card"})
        self.assertRedirects(response, self.new_url(kind="card", format="card"), fetch_redirect_response=False)
        bad = self.client.post(url, {"pick": "card:a4"})
        self.assertRedirects(bad, url, fetch_redirect_response=False)

    def test_rights_box_brings_in_the_website_photos(self):
        url = reverse("creative_assets:create", args=[self.project.pk])
        self.project.website_url = "https://asha.example/"
        self.project.save()
        found = [{"url": "https://asha.example/logo.png", "is_logo": True, "alt": ""},
                 {"url": "https://asha.example/salon.jpg", "is_logo": False, "alt": ""}]
        with mock.patch("apps.creative_assets.design_views.candidate_images", return_value=found), \
                mock.patch("apps.creative_assets.importing.candidate_images", return_value=found):
            page_ = self.client.get(url)
            self.assertContains(page_, "Use the 2 photos from my website")
            self.client.post(url, {"pick": "flyer:a5"})  # box not ticked: nothing is brought in
            self.assertFalse(ImageImportJob.objects.exists())
            self.client.post(url, {"pick": "flyer:a5", "rights": "on"})
        job = ImageImportJob.objects.get()
        self.assertEqual(job.urls, [f["url"] for f in found])

    def test_only_the_owner(self):
        other = get_user_model().objects.create_user("x", password="x-long-pass-1")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("creative_assets:create", args=[self.project.pk])).status_code, 404)
        self.assertEqual(self.client.get(self.new_url(kind="card")).status_code, 404)


class EditorPageTests(StudioCase):
    def test_business_card_studio(self):
        profile = BusinessProfile.objects.create(project=self.project)
        ProfileFact.objects.create(profile=profile, key=FactKey.EMAIL, value="hello@asha.example",
                                   source=ProfileFact.Source.WEBSITE, status=ProfileFact.Status.SUGGESTED)
        response = self.client.get(self.new_url(kind="card"))
        self.assertContains(response, "Business card studio")
        self.assertContains(response, "design-kinds.js")
        self.assertContains(response, "qrcode-1.4.4.js")
        data = response.context["data"]
        self.assertEqual((data["kind"], data["format"], data["formats"]), ("card", "card", ["card"]))
        self.assertEqual(data["pageLimits"], (2, 2))
        self.assertEqual(data["print"]["card"], {"mm": (91, 61), "bleed": 3})
        self.assertEqual(data["sizes"]["card"], (1080, 724))
        self.assertEqual(data["biz"]["email"], "hello@asha.example")

    def test_words_typed_without_a_website(self):
        self.project.business_details = "Saluni Sinza. Piga 0712 345 678 au andika asha@mail.example."
        self.project.save()
        biz = self.client.get(self.new_url(kind="flyer")).context["data"]["biz"]
        self.assertEqual(biz["phones"], ["0712 345 678"])
        self.assertEqual(biz["email"], "asha@mail.example")
        self.assertEqual(biz["website"], "")

    def test_unknown_kind_or_size_falls_back(self):
        data = self.client.get(self.new_url(kind="rocket")).context["data"]
        self.assertEqual((data["kind"], data["format"]), ("poster", "square"))
        data = self.client.get(self.new_url(kind="flyer", format="square")).context["data"]
        self.assertEqual((data["kind"], data["format"]), ("flyer", "a5"))
        event = self.client.get(self.new_url(kind="event", format="portrait"))
        self.assertEqual(event.context["data"]["format"], "portrait")
        self.assertContains(event, "WhatsApp Status")

    def test_photos_endpoint(self):
        response = self.client.get(reverse("creative_assets:design_photos", args=[self.project.pk]))
        self.assertEqual(response.json(), {"photos": [], "logos": [], "importing": False})


class SaveTests(StudioCase):
    def test_business_card_with_front_and_back(self):
        design = {"pages": [page("Asha Salon", height=724), page("Asha Mussa", "Mmiliki", height=724)],
                  "info": {"person": "Asha Mussa"}}
        response = self.save("card", "card", design, (1080, 724))
        self.assertEqual(response.status_code, 200, response.content)
        poster = Poster.objects.get()
        self.assertEqual((poster.kind, poster.format, poster.width, poster.height), ("card", "card", 1080, 724))
        self.assertEqual(poster.page_count, 2)
        self.assertEqual(poster.design["info"]["person"], "Asha Mussa")
        self.assertEqual(poster.headline, "Asha Salon")
        edit = self.client.get(reverse("creative_assets:design_edit", args=[self.project.pk, poster.pk]))
        self.assertEqual(edit.context["data"]["kind"], "card")
        self.assertContains(edit, "Business card studio")

    def test_card_needs_two_pages(self):
        response = self.save("card", "card", {"pages": [page("Front", height=724)]}, (1080, 724))
        self.assertEqual(response.status_code, 400)
        response = self.save("card", "card", page("Front", height=724), (1080, 724))
        self.assertEqual(response.status_code, 400)

    def test_profile_pages_and_their_pictures(self):
        pages = [page(f"Page {i}", height=1527) for i in range(5)]
        self.assertEqual(self.save("profile", "a4", {"pages": pages}, (1080, 1527)).status_code, 200)
        self.assertEqual(Poster.objects.get().page_count, 5)
        pages[3]["objects"].append({"type": "Image", "src": "https://evil.example/x.jpg"})
        self.assertEqual(self.save("profile", "a4", {"pages": pages}, (1080, 1527)).status_code, 400)
        self.assertEqual(self.save("profile", "a4", {"pages": [page("x")] * 13}, (1080, 1527)).status_code, 400)

    def test_flyer_and_event_sizes(self):
        self.assertEqual(self.save("flyer", "a5", page("Ofa"), (1080, 1532)).status_code, 200)
        self.assertEqual(self.save("flyer", "square", page("Ofa"), (1080, 1080)).status_code, 400)
        self.assertEqual(self.save("flyer", "a4", page("Ofa"), (1080, 1532)).status_code, 400)  # wrong picture size
        response = self.save("event", "invite", page("Juma & Asha", "Mwaliko wa harusi"), (1080, 1494))
        self.assertEqual(response.status_code, 200)
        event = Poster.objects.get(kind="event")
        self.assertEqual(event.flags, [])  # personal words are not checked against the business facts
        self.assertEqual(self.save("rocket", "a4", page("x"), (1080, 1527)).status_code, 400)

    def test_existing_design_keeps_its_kind(self):
        self.save("flyer", "a4", page("Ofa"), (1080, 1527))
        poster = Poster.objects.get()
        response = self.client.post(self.save_url, {"kind": "poster", "format": "a4", "poster": poster.pk,
                                                    "design": json.dumps(page("Ofa mpya")), "picture": png((1080, 1527))})
        self.assertEqual(response.status_code, 200)
        poster.refresh_from_db()
        self.assertEqual((poster.kind, poster.headline), ("flyer", "Ofa mpya"))

    def test_classic_poster_form_offers_only_social_sizes(self):
        form = PosterForm(project=self.project)
        self.assertEqual([c[0] for c in form.fields["format"].choices], ["square", "portrait", "landscape", "feed"])


class FlowTests(StudioCase):
    def test_report_page_leads_to_the_studio(self):
        analysis = WebsiteAnalysis.objects.create(project=self.project, start_url="https://asha.example/",
                                                  status=WebsiteAnalysis.Status.COMPLETED)
        response = self.client.get(analysis.get_absolute_url())
        self.assertContains(response, "Next: choose what to create")
        self.assertContains(response, reverse("creative_assets:create", args=[self.project.pk]))
        running = WebsiteAnalysis.objects.create(project=self.project, start_url="https://asha.example/",
                                                 status=WebsiteAnalysis.Status.RUNNING)
        self.assertNotContains(self.client.get(running.get_absolute_url()), "Next: choose what to create")

    def test_project_page_leads_to_the_studio(self):
        response = self.client.get(self.project.get_absolute_url())
        self.assertContains(response, "What do you want to create?")

    def test_start_without_a_website(self):
        response = self.client.post(reverse("projects:create"), {
            "studio": "1", "name": "", "business_name": "Harusi ya Juma na Asha", "website_url": "",
            "business_details": "Harusi Dar es Salaam, Februari."})
        project = Project.objects.get(business_name="Harusi ya Juma na Asha")
        self.assertEqual(project.name, "Harusi ya Juma na Asha")
        self.assertRedirects(response, reverse("creative_assets:create", args=[project.pk]), fetch_redirect_response=False)
        form = self.client.get(reverse("projects:create") + "?studio=1")
        self.assertContains(form, "Continue to the studio")

    def test_project_needs_a_name(self):
        response = self.client.post(reverse("projects:create"), {"name": "", "business_name": "", "business_details": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Project.objects.filter(business_details="x").exists())

    def test_home_offers_a_start_without_a_website(self):
        response = self.client.get("/")
        self.assertContains(response, "No website?")
        self.assertContains(response, reverse("projects:create") + "?studio=1")
        self.client.logout()
        self.assertContains(self.client.get("/"), "/signup/?next=")
