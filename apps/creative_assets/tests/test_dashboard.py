"""The studio dashboard: one page with everything (DEC-039)."""

import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.creative_assets.dashboard import GALLERY, GALLERY_ROWS, PRODUCTS
from apps.creative_assets.models import Poster
from apps.projects.models import Project


class DashboardTests(TestCase):
    def setUp(self):
        media_root = tempfile.mkdtemp()
        media = override_settings(MEDIA_ROOT=media_root)
        media.enable()
        self.addCleanup(media.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
        self.user = get_user_model().objects.create_user("baraka", password="x-long-pass-1")
        self.client.force_login(self.user)

    def test_guests_still_see_the_home_page(self):
        self.client.logout()
        response = self.client.get("/")
        self.assertTemplateUsed(response, "core/home.html")

    def test_signed_in_home_is_the_dashboard(self):
        response = self.client.get("/")
        self.assertTemplateUsed(response, "creative_assets/dashboard.html")
        self.assertContains(response, "What will you <span class=\"db-hero__accent\">design today?</span>", html=False)
        for product in PRODUCTS:
            self.assertContains(response, str(product[4]))
        self.assertContains(response, "Quick pack")
        self.assertContains(response, f"{len(GALLERY)} templates")
        for key, title, _items in GALLERY_ROWS:
            self.assertContains(response, str(title))
            self.assertContains(response, f'data-row="{key}"')
        self.assertContains(response, reverse("scan:start"))

    def test_every_gallery_picture_exists(self):
        for kind, fmt, _e, template, _l in GALLERY:
            self.assertTrue(finders.find(f"img/templates/{kind}-{template}.webp"), f"{kind}-{template}")
            self.assertIn(fmt, Poster.KIND_FORMATS[kind])
        for product in PRODUCTS:
            self.assertTrue(finders.find(f"img/templates/{product[6]}.webp"), product[6])
            self.assertIn(product[2], Poster.KIND_FORMATS[product[1]])

    def test_phase_one_has_at_least_eighty_templates_and_no_repeats(self):
        self.assertGreaterEqual(len(GALLERY), 84)
        keys = [(kind, template) for kind, _f, _e, template, _l in GALLERY]
        self.assertEqual(len(keys), len(set(keys)))

    def test_dashboard_is_quick(self):
        for i in range(3):
            project = Project.objects.create(owner=self.user, name=f"Duka {i}", business_name=f"Duka {i}")
            for j in range(4):
                Poster.objects.create(project=project, headline=f"P{j}", width=1080, height=1080, file="x.jpg")
        with self.assertNumQueries(7):
            self.client.get("/")

    def test_tiles_use_the_chosen_business(self):
        first = Project.objects.create(owner=self.user, name="Kwanza", business_name="Kwanza")
        second = Project.objects.create(owner=self.user, name="Pili", business_name="Pili")
        response = self.client.get(f"/?business={first.pk}")
        self.assertEqual(response.context["current"], first)
        self.assertContains(response, f"business={first.pk}")
        other_user = get_user_model().objects.create_user("x", password="x-long-pass-1")
        foreign = Project.objects.create(owner=other_user, name="Siri")
        response = self.client.get(f"/?business={foreign.pk}")
        self.assertEqual(response.context["current"], second)  # newest of their own, never someone else's

    def test_designs_from_every_business(self):
        project = Project.objects.create(owner=self.user, name="Duka")
        Poster.objects.create(project=project, kind="card", format="card", headline="Kadi yangu", width=1080, height=724,
                              file="x.jpg", design={"pages": [{"objects": []}, {"objects": []}]})
        response = self.client.get("/")
        self.assertContains(response, "Kadi yangu")
        self.assertContains(response, "2 pages")
        self.assertContains(response, reverse("creative_assets:design_edit", args=[project.pk, Poster.objects.get().pk]))


class StartTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("baraka", password="x-long-pass-1")
        self.client.force_login(self.user)
        self.url = reverse("core:studio_start")

    def test_tile_with_a_business_opens_the_studio(self):
        project = Project.objects.create(owner=self.user, name="Duka")
        response = self.client.get(self.url, {"kind": "event", "format": "invite", "event": "pledge",
                                              "template": "emerald", "business": project.pk})
        self.assertRedirects(response, reverse("creative_assets:design_new", args=[project.pk])
                             + "?kind=event&format=invite&event=pledge&template=emerald", fetch_redirect_response=False)
        page = self.client.get(response["Location"])
        self.assertEqual(page.context["data"]["start"]["event"], "pledge")
        self.assertEqual(page.context["data"]["start"]["template"], "emerald")

    def test_without_a_business_it_asks_who_it_is_for(self):
        response = self.client.get(self.url, {"kind": "card", "format": "card"})
        self.assertContains(response, "Who is this design for?")
        response = self.client.post(self.url, {"kind": "card", "format": "card", "business_name": "Harusi ya Neema",
                                               "business_details": "Simu 0712 345 678"})
        project = Project.objects.get()
        self.assertEqual((project.name, project.business_name), ("Harusi ya Neema", "Harusi ya Neema"))
        self.assertRedirects(response, reverse("creative_assets:design_new", args=[project.pk]) + "?kind=card&format=card",
                             fetch_redirect_response=False)

    def test_other_peoples_business_and_bad_values(self):
        other = get_user_model().objects.create_user("x", password="x-long-pass-1")
        foreign = Project.objects.create(owner=other, name="Siri")
        self.assertEqual(self.client.get(self.url, {"kind": "card", "business": foreign.pk}).status_code, 404)
        mine = Project.objects.create(owner=self.user, name="Duka")
        response = self.client.get(self.url, {"kind": "rocket", "format": "x", "template": "<b>", "business": mine.pk})
        self.assertRedirects(response, reverse("creative_assets:design_new", args=[mine.pk]) + "?kind=poster&format=feed",
                             fetch_redirect_response=False)

    def test_login_lands_on_the_dashboard(self):
        self.client.logout()
        response = self.client.post(reverse("login"), {"username": "baraka", "password": "x-long-pass-1"})
        self.assertRedirects(response, "/", fetch_redirect_response=False)
