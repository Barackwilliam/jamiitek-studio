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
    def test_old_chooser_address_opens_the_dashboard(self):
        response = self.client.get(reverse("creative_assets:create", args=[self.project.pk]))
        self.assertRedirects(response, f"/?business={self.project.pk}#create", fetch_redirect_response=False)

    def test_pick_opens_the_right_studio(self):
        url = reverse("creative_assets:create", args=[self.project.pk])
        response = self.client.post(url, {"pick": "card:card"})
        self.assertRedirects(response, self.new_url(kind="card", format="card"), fetch_redirect_response=False)
        bad = self.client.post(url, {"pick": "card:a4"})
        self.assertRedirects(bad, f"/?business={self.project.pk}#create", fetch_redirect_response=False)

    def test_rights_box_brings_in_the_website_photos(self):
        url = reverse("creative_assets:create", args=[self.project.pk])
        self.project.website_url = "https://asha.example/"
        self.project.save()
        found = [{"url": "https://asha.example/logo.png", "is_logo": True, "alt": ""},
                 {"url": "https://asha.example/salon.jpg", "is_logo": False, "alt": ""}]
        with mock.patch("apps.creative_assets.design_views.candidate_images", return_value=found), \
                mock.patch("apps.creative_assets.importing.candidate_images", return_value=found), \
                mock.patch("apps.creative_assets.dashboard.candidate_images", return_value=found):
            page_ = self.client.get(f"/?business={self.project.pk}")
            self.assertContains(page_, "We found 2 photos on your website")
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
        self.assertContains(response, f"/?business={self.project.pk}#create")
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
        self.assertRedirects(response, f"/?business={project.pk}#create", fetch_redirect_response=False)
        form = self.client.get(reverse("projects:create") + "?studio=1")
        self.assertContains(form, "Continue to the studio")

    def test_project_needs_a_name(self):
        response = self.client.post(reverse("projects:create"), {"name": "", "business_name": "", "business_details": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Project.objects.filter(business_details="x").exists())

    def test_home_offers_a_start_without_a_website(self):
        response = self.client.get("/")  # signed in: the dashboard
        self.assertContains(response, reverse("projects:create") + "?studio=1")
        self.client.logout()
        guest = self.client.get("/")
        self.assertContains(guest, "No website?")
        self.assertContains(guest, 'href="/studio/try/?kind=card&amp;format=card&amp;template=navy"')


class PhaseOneTests(StudioCase):
    """YouTube thumbnails, certificates, save the date and custom sizes (DEC-041)."""

    def test_youtube_thumbnail_size(self):
        page_ = self.client.get(self.new_url(kind="poster", format="youtube"))
        self.assertEqual(page_.context["data"]["sizes"]["youtube"], (1280, 720))
        response = self.save("poster", "youtube", page("Jinsi ya kupata wateja"), (1280, 720))
        self.assertEqual(response.status_code, 200, response.content)
        poster = Poster.objects.get(pk=response.json()["id"])
        self.assertEqual((poster.width, poster.height), (1280, 720))

    def test_certificate_studio(self):
        page_ = self.client.get(self.new_url(kind="certificate", format="a4l"))
        self.assertContains(page_, "Certificate studio")
        self.assertContains(page_, "design-themes.js")
        self.assertEqual(page_.context["data"]["print"]["a4l"], {"mm": (297, 210), "bleed": 0})
        design = page("CHETI CHA KUHITIMU", "Amina Juma", height=1080)
        design["info"] = {"person": "Amina Juma"}
        response = self.save("certificate", "a4l", design, (1527, 1080))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(Poster.objects.get(pk=response.json()["id"]).kind, "certificate")

    def test_save_the_date_event(self):
        page_ = self.client.get(self.new_url(kind="event", format="invite", event="savedate", template="arch"))
        self.assertEqual(page_.context["data"]["start"]["event"], "savedate")
        self.assertEqual(page_.context["data"]["start"]["template"], "arch")

    def test_custom_size_is_any_size_within_limits(self):
        page_ = self.client.get(self.new_url(kind="poster", format="custom", w=1200, h=628))
        self.assertEqual(page_.context["data"]["sizes"]["custom"], (1200, 628))
        self.assertTrue(page_.context["data"]["start"]["askSize"])
        self.assertContains(page_, 'id="ds-size-dialog"')
        response = self.client.post(self.save_url, {"kind": "poster", "format": "custom", "width": 1200, "height": 628,
                                                    "design": json.dumps(page("Ofa")), "picture": png((1200, 628))})
        self.assertEqual(response.status_code, 200, response.content)
        poster = Poster.objects.get(pk=response.json()["id"])
        self.assertEqual((poster.format, poster.width, poster.height), ("custom", 1200, 628))
        again = self.client.get(reverse("creative_assets:design_edit", args=[self.project.pk, poster.pk]))
        self.assertEqual(again.context["data"]["sizes"]["custom"], (1200, 628))
        self.assertFalse(again.context["data"]["start"]["askSize"])

    def test_custom_size_outside_the_limits_falls_back(self):
        self.assertEqual(Poster.size_for("custom", 50, 9000), Poster.CUSTOM_DEFAULT)
        self.assertEqual(Poster.size_for("custom", "x", None), Poster.CUSTOM_DEFAULT)
        self.assertEqual(Poster.size_for("square"), (1080, 1080))
        response = self.client.post(self.save_url, {"kind": "poster", "format": "custom", "width": 50, "height": 9000,
                                                    "design": json.dumps(page("Ofa")), "picture": png((50, 9000))})
        self.assertEqual(response.status_code, 400)


class OnDeviceTests(StudioCase):
    """Designs and uploaded photos are kept in the browser (DEC-042); the editor only says which one to open."""

    def test_editor_knows_the_business_and_the_device_design(self):
        page_ = self.client.get(self.new_url(kind="poster", format="square", local="dmy81ast7bcd65a0399ba6465"))
        data = page_.context["data"]
        self.assertEqual(data["projectId"], self.project.pk)
        self.assertEqual(data["start"]["local"], "dmy81ast7bcd65a0399ba6465")
        self.assertEqual(data["urls"]["editor"], reverse("creative_assets:design_new", args=[self.project.pk]))
        self.assertContains(page_, "studio-store.js")
        self.assertContains(page_, "Saved on this device")

    def test_a_bad_device_id_is_ignored(self):
        for bad in ("../x", "D123", "d1", "d" + "a" * 60, "<script>"):
            page_ = self.client.get(self.new_url(kind="poster", format="square") + f"&local={bad}")
            self.assertEqual(page_.context["data"]["start"]["local"], "")

    def test_dashboard_offers_backup_and_keeps_old_designs(self):
        Poster.objects.create(project=self.project, headline="Ya zamani", width=1080, height=1080, file="x.jpg")
        page_ = self.client.get("/")
        self.assertContains(page_, "studio-store.js")
        self.assertContains(page_, 'id="db-device"')
        self.assertContains(page_, "Back up my designs")
        self.assertContains(page_, "Restore a backup")
        self.assertContains(page_, "Saved online earlier")
        self.assertContains(page_, "Ya zamani")


class DeleteSavedOnlineTests(StudioCase):
    """People can delete designs saved on the server before DEC-042, one or all, to free space (DEC-043)."""

    def make(self, project=None, headline="Ya zamani"):
        resp = self.save("poster", "square", {"version": "6", "objects": [], "headline": headline}, (1080, 1080))
        poster = Poster.objects.order_by("-pk").first()
        if project is not None:
            poster.project = project
            poster.save()
        return poster

    def stored(self, poster):
        return poster.file.storage.exists(poster.file.name)

    def test_dashboard_shows_delete_buttons(self):
        self.make()
        page_ = self.client.get("/")
        self.assertContains(page_, reverse("core:studio_delete_saved"))
        self.assertContains(page_, 'name="next" value="dashboard"')
        self.assertContains(page_, "Delete it (1)")

    def test_delete_one_returns_to_dashboard_and_removes_file(self):
        poster = self.make()
        self.assertTrue(self.stored(poster))
        resp = self.client.post(reverse("creative_assets:poster_delete", args=[self.project.pk, poster.pk]),
                                {"next": "dashboard"})
        self.assertRedirects(resp, "/#designs", fetch_redirect_response=False)
        self.assertFalse(Poster.objects.exists())
        self.assertFalse(self.stored(poster))

    def test_delete_all_removes_only_own_designs(self):
        mine = [self.make(), self.make(headline="Nyingine")]
        other_user = get_user_model().objects.create_user("juma", password="x-long-pass-2")
        other_project = Project.objects.create(owner=other_user, name="Juma Shop")
        theirs = self.make(project=other_project)
        resp = self.client.post(reverse("core:studio_delete_saved"))
        self.assertRedirects(resp, "/#designs", fetch_redirect_response=False)
        self.assertEqual(list(Poster.objects.values_list("pk", flat=True)), [theirs.pk])
        self.assertFalse(any(self.stored(p) for p in mine))
        self.assertTrue(self.stored(theirs))

    def test_delete_all_needs_post_and_sign_in(self):
        self.make()
        self.assertEqual(self.client.get(reverse("core:studio_delete_saved")).status_code, 405)
        self.client.logout()
        self.client.post(reverse("core:studio_delete_saved"))
        self.assertEqual(Poster.objects.count(), 1)


class LiveTilesTests(StudioCase):
    """The hero greets by the time of day and shows four tiles that start a design (DEC-044)."""

    def test_four_tiles_start_designs(self):
        page_ = self.client.get("/")
        tiles = page_.context["spotlight"]
        self.assertEqual(len(tiles), 4)
        self.assertContains(page_, 'class="db-bento"')
        for t in tiles:
            self.assertTrue(t["url"].startswith(reverse("core:studio_start")))
            self.assertEqual(self.client.get(t["url"]).status_code, 302)
        self.assertIn("format=custom", tiles[3]["url"])

    def test_greeting_and_season_follow_the_date(self):
        from datetime import datetime
        from apps.creative_assets.dashboard import _greeting, _spotlight
        self.assertIn("morning", str(_greeting(datetime(2026, 12, 29, 8))))
        self.assertIn("afternoon", str(_greeting(datetime(2026, 12, 29, 14))))
        self.assertIn("evening", str(_greeting(datetime(2026, 12, 29, 21))))
        self.assertEqual(str(_spotlight(datetime(2026, 12, 29, 8), None)[0]["title"]), "New Year 2027")
        self.assertEqual(str(_spotlight(datetime(2027, 1, 5, 8), None)[0]["title"]), "New Year 2027")
        self.assertEqual(str(_spotlight(datetime(2027, 4, 2, 8), None)[0]["title"]), "Easter")
        self.assertIn("morning-sun", _spotlight(datetime(2027, 7, 1, 8), None)[0]["image"])
