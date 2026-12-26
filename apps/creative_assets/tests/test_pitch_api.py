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


@override_settings(PITCH_API_KEY=KEY)
class PremiumPitchPosterTests(TestCase):
    def post(self, body):
        return self.client.post(reverse("pitch-poster"), data=json.dumps(body),
                                content_type="application/json", HTTP_X_PITCH_KEY=KEY)

    def test_renders_premium_poster(self):
        from io import BytesIO
        from PIL import Image
        resp = self.post({"template": "pitch", "business_name": "Liary's Bar And Guest House",
                          "category_label": "Nyumba ya wageni", "city": "Mbeya",
                          "phone": "0718 078 846", "brand_color": "#0369A1"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "image/jpeg")
        self.assertEqual(Image.open(BytesIO(resp.content)).size, (1080, 1350))

    def test_long_name_and_no_phone_still_render(self):
        resp = self.post({"template": "pitch", "business_name": "A " * 60, "brand_color": "bad"})
        self.assertEqual(resp.status_code, 200)

    def test_needs_business_name(self):
        self.assertEqual(self.post({"template": "pitch"}).status_code, 400)
