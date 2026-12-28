from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.projects.models import Project
from apps.website_analyzer import guest
from apps.website_analyzer.models import AnalyzedPage, WebsiteAnalysis, WebsiteReport
from apps.website_analyzer.report import queue_report_after_analysis

PUBLIC_IP = "93.184.215.14"


def public_resolver(hostname, port):
    return [PUBLIC_IP]


def poor_page(url="https://poor.example/"):
    return {
        "url": url, "status": "success", "http_status": 200, "title": "", "text": "Karibu",
        "images": [{"url": url + "a.jpg", "alt": ""}],
        "technical": {"viewport": "", "robots": "noindex", "favicon": False, "scripts": 40,
                      "forms": 0, "tel_links": 0, "mailto_links": 0, "whatsapp_links": 0,
                      "h1_count": 0, "load_ms": 3200, "html_bytes": 900_000, "https": False},
    }


class GuestScanTestCase(TestCase):
    def setUp(self):
        patcher = mock.patch(
            "apps.website_analyzer.url_safety.resolve_host", side_effect=public_resolver
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def start_scan(self, client=None, url="poor.example"):
        return (client or self.client).post(reverse("scan:start"), {"url": url})

    def finish(self, scan, pages=None):
        for position, fields in enumerate(pages or [poor_page()], start=1):
            AnalyzedPage.objects.create(analysis=scan, position=position, **fields)
        scan.status = WebsiteAnalysis.Status.COMPLETED
        scan.save()
        return scan


class StartGuestScanTests(GuestScanTestCase):
    def test_guest_scan_is_short_has_no_project_and_sets_a_cookie(self):
        response = self.start_scan()

        scan = WebsiteAnalysis.objects.get()
        self.assertRedirects(response, reverse("scan:detail", args=[scan.pk]),
                             fetch_redirect_response=False)
        self.assertIsNone(scan.project)
        self.assertEqual(scan.max_pages, 3)
        self.assertEqual(scan.start_url, "https://poor.example/")
        cookie = response.cookies[guest.COOKIE_NAME]
        self.assertTrue(cookie["httponly"])
        self.assertNotIn(scan.guest_token_hash, cookie.value)  # only the hash is stored
        self.assertEqual(Project.objects.count(), 0)

    def test_empty_and_unsafe_addresses_are_refused_on_the_home_page(self):
        response = self.start_scan(url="")
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Enter your website address", status_code=400)

        with mock.patch("apps.website_analyzer.url_safety.resolve_host",
                        return_value=["10.0.0.5"]):
            response = self.start_scan(url="intranet.example")
        self.assertContains(response, "private or reserved network", status_code=400)
        self.assertEqual(WebsiteAnalysis.objects.count(), 0)

    @override_settings(GUEST_SCANS_PER_IP_PER_DAY=2)
    def test_guests_get_a_few_scans_a_day(self):
        self.start_scan()
        self.start_scan()
        response = self.start_scan()

        self.assertContains(response, "used today", status_code=429)
        self.assertEqual(WebsiteAnalysis.objects.count(), 2)

    @override_settings(GUEST_SCANS_PER_DAY=1)
    def test_all_guests_together_have_a_daily_cap(self):
        self.start_scan()
        response = self.start_scan(client=self.client_class(REMOTE_ADDR="203.0.113.9"))

        self.assertEqual(response.status_code, 429)

    def test_one_browser_keeps_one_token_for_several_scans(self):
        self.start_scan()
        self.start_scan(url="other.example")

        hashes = set(WebsiteAnalysis.objects.values_list("guest_token_hash", flat=True))
        self.assertEqual(len(hashes), 1)

    def test_signed_in_user_gets_a_project_and_the_website_report(self):
        # DEC-038: signed-in owners see the website report first and then choose what to create.
        user = get_user_model().objects.create_user("amina", password="a-long-password-1")
        self.client.force_login(user)

        response = self.start_scan()
        again = self.start_scan()  # same website again: same project, the running analysis

        project = Project.objects.get()
        self.assertEqual(project.owner, user)
        self.assertEqual(project.name, "poor.example")
        analysis = WebsiteAnalysis.objects.get()
        self.assertEqual(analysis.project, project)
        self.assertRedirects(response, analysis.get_absolute_url(), fetch_redirect_response=False)
        self.assertRedirects(again, analysis.get_absolute_url(), fetch_redirect_response=False)


class GuestScanPageTests(GuestScanTestCase):
    def test_other_browsers_cannot_see_a_guest_scan(self):
        self.start_scan()
        scan = WebsiteAnalysis.objects.get()

        other = self.client_class()
        self.assertEqual(other.get(reverse("scan:detail", args=[scan.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("scan:detail", args=[scan.pk])).status_code, 200)

    def test_running_scan_refreshes_and_shows_progress(self):
        self.start_scan()
        scan = WebsiteAnalysis.objects.get()

        response = self.client.get(reverse("scan:detail", args=[scan.pk]))

        self.assertContains(response, 'http-equiv="refresh"')
        self.assertContains(response, "0 of up to 3 pages read")

    @override_settings(GUEST_SCAN_FINDINGS_SHOWN=2)
    def test_finished_scan_shows_scores_and_only_the_top_problems(self):
        self.start_scan()
        scan = self.finish(WebsiteAnalysis.objects.get())

        response = self.client.get(reverse("scan:detail", args=[scan.pk]))

        self.assertNotContains(response, 'http-equiv="refresh"')
        self.assertContains(response, 'class="score-ring"')
        self.assertEqual(len(response.context["findings"]), 2)
        self.assertTrue(all(c["status"] == "problem" for c in response.context["findings"]))
        self.assertGreater(response.context["locked_findings"], 0)
        self.assertContains(response, "Unlock the full report")
        self.assertNotContains(response, "Print or save as PDF")  # no full report for guests

    def test_failed_scan_explains_and_offers_another_try(self):
        self.start_scan()
        scan = WebsiteAnalysis.objects.get()
        scan.status = WebsiteAnalysis.Status.FAILED
        scan.error_message = "We could not reach this website."
        scan.save()

        response = self.client.get(reverse("scan:detail", args=[scan.pk]))

        self.assertContains(response, "We could not reach this website.")

    def test_guest_scans_get_no_ai_report_or_profile_suggestions(self):
        self.start_scan()
        scan = self.finish(WebsiteAnalysis.objects.get())

        with mock.patch("apps.website_analyzer.report.text_provider_is_configured",
                        return_value=True):
            queue_report_after_analysis(sender=WebsiteAnalysis, analysis=scan)
        from apps.business_profiles.suggestions import refresh_suggestions_after_analysis
        refresh_suggestions_after_analysis(sender=WebsiteAnalysis, analysis=scan)

        self.assertFalse(WebsiteReport.objects.exists())

    def test_preview_puts_problems_before_warnings(self):
        audit = {"checks": [
            {"ref": "C1", "status": "warning"}, {"ref": "C2", "status": "good"},
            {"ref": "C3", "status": "problem"}, {"ref": "C4", "status": "warning"},
        ]}

        shown = guest.preview(audit, shown=2)

        self.assertEqual([c["ref"] for c in shown["findings"]], ["C3", "C1"])
        self.assertEqual(shown["locked_findings"], 1)
        self.assertEqual(shown["passed"], 1)
        self.assertEqual(shown["total_checks"], 4)


class ClaimGuestScanTests(GuestScanTestCase):
    password = "a-long-password-1"

    def test_signing_up_moves_the_scan_into_a_project_and_starts_the_full_analysis(self):
        self.start_scan()
        scan = self.finish(WebsiteAnalysis.objects.get())
        scan_url = reverse("scan:detail", args=[scan.pk])

        response = self.client.post(
            reverse("signup") + "?next=" + scan_url,
            {"name": "Amina", "email": "amina@duka.co.tz", "password": self.password,
             "next": scan_url},
        )

        self.assertRedirects(response, scan_url, fetch_redirect_response=False)
        scan.refresh_from_db()
        project = scan.project
        self.assertEqual(project.owner.email, "amina@duka.co.tz")
        self.assertEqual(scan.guest_token_hash, "")
        full = project.analyses.first()
        self.assertNotEqual(full, scan)
        self.assertEqual(full.max_pages, 8)
        self.assertEqual(full.status, WebsiteAnalysis.Status.QUEUED)

        # The scan address now leads to the full analysis.
        follow = self.client.get(scan_url)
        self.assertRedirects(follow, full.get_absolute_url(), fetch_redirect_response=False)

    def test_logging_in_without_next_goes_to_the_moved_scan(self):
        get_user_model().objects.create_user("juma", password=self.password)
        self.start_scan()

        response = self.client.post(reverse("login"),
                                    {"username": "juma", "password": self.password})

        scan = WebsiteAnalysis.objects.order_by("pk").first()
        self.assertIsNotNone(scan.project)
        # Still running, so it is shown as it is; no second analysis yet.
        self.assertEqual(WebsiteAnalysis.objects.count(), 1)
        self.assertRedirects(response, scan.get_absolute_url(), fetch_redirect_response=False)

    def test_logging_in_with_no_scan_goes_to_projects(self):
        get_user_model().objects.create_user("juma", password=self.password)

        response = self.client.post(reverse("login"),
                                    {"username": "juma", "password": self.password})

        self.assertRedirects(response, reverse("projects:list"), fetch_redirect_response=False)

    def test_signup_ignores_unsafe_next(self):
        response = self.client.post(
            reverse("signup"),
            {"name": "Amina", "email": "amina@duka.co.tz", "password": self.password,
             "next": "https://evil.example/"},
        )

        self.assertRedirects(response, reverse("projects:list"), fetch_redirect_response=False)


class CleanupTests(GuestScanTestCase):
    def test_old_unclaimed_guest_scans_are_deleted(self):
        self.start_scan()
        self.start_scan(url="other.example")
        old, new = WebsiteAnalysis.objects.order_by("pk")
        for scan in (old, new):
            scan.status = WebsiteAnalysis.Status.COMPLETED
            scan.save()
        WebsiteAnalysis.objects.filter(pk=old.pk).update(
            created_at=timezone.now() - timedelta(days=8))

        self.assertEqual(guest.delete_old_guest_scans(), 1)
        self.assertEqual(list(WebsiteAnalysis.objects.all()), [new])
