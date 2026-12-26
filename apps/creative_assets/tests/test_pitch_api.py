import json

from django.test import TestCase, override_settings
from django.urls import reverse

KEY = "pitch-key-123"


@override_settings(PITCH_API_KEY=KEY)
class PitchPosterApiTests(TestCase):
    url = None

    def setUp(self):
        self.url = reverse("pitch-poster")

    def post(self, body, key=KEY):
        headers = {"HTTP_X_PITCH_KEY": key} if key is not None else {}
        return self.client.post(self.url, data=json.dumps(body),
                                content_type="application/json", **headers)

    def test_renders_jpeg(self):
        resp = self.post({"headline": "Hoteli Nzuri", "subtext": "Vyumba safi - Moshi",
                          "call_to_action": "Piga au WhatsApp: 0754123456",
                          "brand_color": "#0369A1", "size": "square"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "image/jpeg")
        self.assertTrue(resp.content.startswith(b"\xff\xd8"))

    def test_bad_colour_falls_back(self):
        resp = self.post({"headline": "Duka", "brand_color": "red"})
        self.assertEqual(resp.status_code, 200)

    def test_needs_headline(self):
        self.assertEqual(self.post({"subtext": "x"}).status_code, 400)

    def test_key_required(self):
        self.assertEqual(self.post({"headline": "x"}, key=None).status_code, 403)
        self.assertEqual(self.post({"headline": "x"}, key="wrong").status_code, 403)

    @override_settings(PITCH_API_KEY="")
    def test_hidden_without_key(self):
        self.assertEqual(self.post({"headline": "x"}).status_code, 404)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url, HTTP_X_PITCH_KEY=KEY).status_code, 405)
