from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.projects.models import Project
from apps.website_analyzer.models import WebsiteAnalysis, WebsiteReport

KEY = "test-admin-key-123"


@override_settings(JAMIITEK_ADMIN_KEY=KEY)
class AdminSummaryTests(TestCase):
    def setUp(self):
        self.url = reverse("admin-summary")
        user = get_user_model().objects.create_user("asha", "asha@example.com", "pw-12345678")
        project = Project.objects.create(owner=user, name="Duka", website_url="https://duka.example")
        analysis = WebsiteAnalysis.objects.create(project=project, start_url="https://duka.example",
                                                  status=WebsiteAnalysis.Status.COMPLETED)
        WebsiteReport.objects.create(analysis=analysis, status=WebsiteReport.Status.COMPLETED,
                                     audit={"overall_score": 82})
        WebsiteAnalysis.objects.create(project=Project.objects.create(owner=user, name="Bila ripoti"),
                                       start_url="https://two.example")
        # Free guest scan (DEC-027): no project until the visitor signs up.
        WebsiteAnalysis.objects.create(project=None, start_url="https://guest.example",
                                       guest_token_hash="a" * 64)

    def test_missing_or_wrong_key_is_refused(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.get(self.url, HTTP_X_ADMIN_KEY="wrong").status_code, 403)

    @override_settings(JAMIITEK_ADMIN_KEY="")
    def test_no_key_configured_hides_endpoint(self):
        self.assertEqual(self.client.get(self.url, HTTP_X_ADMIN_KEY="x").status_code, 404)

    def test_summary_with_key(self):
        r = self.client.get(self.url, HTTP_X_ADMIN_KEY=KEY)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["service"], "studio")
        self.assertEqual(data["stats"]["users"], 1)
        self.assertEqual(data["stats"]["projects"], 2)
        self.assertEqual(data["stats"]["analyses"], 3)
        self.assertEqual(data["stats"]["guest_scans"], 1)
        self.assertEqual(data["recent_users"][0]["projects"], 2)
        scores = {a["url"]: a["score"] for a in data["recent_analyses"]}
        self.assertEqual(scores["https://duka.example"], 82)
        self.assertIsNone(scores["https://two.example"])
        guest = next(a for a in data["recent_analyses"] if a["url"] == "https://guest.example")
        self.assertTrue(guest["guest"])
        self.assertEqual(guest["owner"], "")
        self.assertNotIn("password", r.content.decode())

    def test_is_read_only(self):
        self.assertEqual(self.client.post(self.url, HTTP_X_ADMIN_KEY=KEY).status_code, 405)
