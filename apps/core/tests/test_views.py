from unittest import mock

from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse


class HomePageTests(TestCase):
    def test_home_page_renders(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/home.html")
        self.assertContains(response, "JamiiTek")

    def test_home_page_offers_the_free_scan_without_old_status_text(self):
        response = self.client.get(reverse("core:home"))

        self.assertNotContains(response, "not available yet")
        self.assertContains(response, 'action="/scan/"')
        self.assertContains(response, "Create my content")

    def test_home_page_shows_real_templates_that_open_in_the_studio(self):
        # DEC-045: real templates in place of made-up cards, and no video while video is parked.
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "img/showcase/event-classic.webp")
        self.assertContains(response, 'class="lp-wall"')
        # DEC-047: a template opens in the studio straight away, no account needed first.
        self.assertContains(response, "/studio/try/?kind=event&amp;format=invite&amp;event=wedding")
        self.assertContains(response, 'id="plans"')
        self.assertNotContains(response, "Reel video")
        self.assertNotContains(response, "Safari Coffee House")

    def test_every_showcase_picture_exists(self):
        from django.contrib.staticfiles import finders
        from apps.core import landing
        names = {name for row in landing.WALL for name in row} | set(landing.OCCASIONS)
        names |= {c[3] for c in landing.CATEGORIES}
        for name in sorted(names | set(landing._T)):
            with self.subTest(name=name):
                self.assertIsNotNone(finders.find(f"img/showcase/{name}.webp"))

    def test_home_page_slides_photos_and_loads_only_the_first(self):
        # DEC-046: photos slide behind the headline; only the first loads with the page.
        response = self.client.get(reverse("core:home"))
        for key in ("ofisi", "shop", "designer", "cafe", "market"):
            self.assertContains(response, f"lp-bg__slide--{key}")
        self.assertContains(response, 'rel="preload" as="image" href="/static/img/hero/ofisi.webp"')
        self.assertNotContains(response, "hero/shop.webp")
        self.assertContains(response, "js/home.js")
        self.assertContains(response, 'class="lp-bg__flash"')

    def test_every_hero_photo_exists_in_both_sizes(self):
        from django.contrib.staticfiles import finders
        from apps.core import landing
        for key, _label in landing.HERO_SLIDES:
            for name in (key, f"{key}-m"):
                with self.subTest(name=name):
                    self.assertIsNotNone(finders.find(f"img/hero/{name}.webp"))
        with open(finders.find("css/home.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn(".lp-hero:not(.is-loaded) .lp-bg__slide:nth-child(n+2) { --img: none; }", css)

    def test_home_page_shows_the_no_website_start_card(self):
        # DEC-048: the "No website?" start stands out as a card with clear promises.
        response = self.client.get(reverse("core:home"))
        # The card opens the editor straight away; the account comes later (DEC-047).
        self.assertContains(response, 'class="lp-alt lp-alt--card" href="/studio/try/?kind=card&amp;format=card&amp;template=navy"')
        self.assertNotContains(response, "/accounts/signup/?next=")
        self.assertContains(response, "Start free")
        self.assertContains(response, "No card needed")
        self.assertContains(response, 'class="lp-trust"')
        self.assertNotContains(response, 'class="lp-note"')

    def test_pages_use_jamiitek_colours(self):
        # DEC-032: studio uses JamiiTek's navy and gold, not purple.
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, '<meta name="theme-color" content="#0A2245">')

    def test_studio_theme_does_not_force_white_text_on_every_button(self):
        # A forced white colour made the white "Create a free account" button unreadable.
        from django.contrib.staticfiles import finders
        with open(finders.find("css/studio-theme.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertNotIn(".button, .button:hover", css)
        self.assertNotIn("#7c3aed", css.lower())

    def test_public_pages_make_no_database_queries(self):
        # Keeps the pages a visitor opens first fast (DEC-027).
        for name in ("core:home", "login", "signup"):
            with self.subTest(page=name), self.assertNumQueries(0):
                response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)

    def test_template_comments_never_show_on_pages(self):
        # Django's {# #} only works on one line; longer notes must use
        # {% comment %}, or the note appears as text on the page.
        for name in ("core:home", "login", "signup"):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertNotContains(response, "{#")
                self.assertNotContains(response, "#}")
                self.assertNotContains(response, "fraternal")

    def test_menus_send_the_free_scan_to_leadscout(self):
        response = self.client.get(reverse("core:home"))

        # Header, sidebar and the home page's "Only need a website score?" line.
        self.assertContains(response, 'href="https://scan.jamiitek.co.tz/"', count=3)
        self.assertContains(response, 'href="https://studio.jamiitek.co.tz/"')

    def test_footer_is_one_slim_line(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, 'class="site-foot"')
        self.assertNotContains(response, "BRELA")
        self.assertNotContains(response, "jt-footer.css")

    def test_pages_report_server_time(self):
        response = self.client.get(reverse("core:home"))

        self.assertTrue(response.headers["Server-Timing"].startswith("app;dur="))

    def test_home_page_declares_language_and_skip_link(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, '<html lang="en">')
        self.assertContains(response, 'href="#main"')

    def test_home_page_rejects_post(self):
        response = self.client.post(reverse("core:home"))

        self.assertEqual(response.status_code, 405)


class HealthCheckTests(TestCase):
    def test_health_reports_ok_when_database_available(self):
        response = self.client.get(reverse("core:health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"status": "ok", "checks": {"database": "ok", "worker": "not_seen"}}
        )

    def test_health_is_not_cached(self):
        response = self.client.get(reverse("core:health"))

        self.assertIn("no-store", response["Cache-Control"])

    def test_health_reports_error_without_details_when_database_fails(self):
        secret_detail = "could not open database file /private/path/db.sqlite3"
        with mock.patch(
            "apps.core.views.connection.cursor",
            side_effect=OperationalError(secret_detail),
        ), self.assertLogs("apps.core.views", level="ERROR"):
            response = self.client.get(reverse("core:health"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(), {"status": "error", "checks": {"database": "error"}}
        )
        self.assertNotIn("private", response.content.decode())

    def test_health_rejects_post(self):
        response = self.client.post(reverse("core:health"))

        self.assertEqual(response.status_code, 405)

    def test_health_supports_head(self):
        response = self.client.head(reverse("core:health"))

        self.assertEqual(response.status_code, 200)
