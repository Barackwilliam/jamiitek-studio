"""Trying the studio without an account, and the sign-up window (DEC-047)."""

import json
import secrets

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.creative_assets.models import Poster
from apps.projects.models import Project


# Made up for each run, so no fixed password sits in the code.
STRONG = "Kp-" + secrets.token_hex(8)
SIMPLE = "pw-" + secrets.token_hex(6)


def studio_data(response):
    html = response.content.decode()
    start = html.index('<script id="ds-data" type="application/json">') + len('<script id="ds-data" type="application/json">')
    return json.loads(html[start:html.index("</script>", start)])


class GuestEditorTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_visitor_edits_a_template_without_an_account(self):
        url = reverse("core:studio_try") + "?kind=poster&format=square&template=thank-you"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = studio_data(response)
        self.assertTrue(data["guest"])
        self.assertEqual(data["projectId"], "guest")
        self.assertEqual(data["start"]["template"], "thank-you")
        self.assertEqual(data["urls"]["save"], "")
        self.assertEqual(data["urls"]["upload"], "")
        self.assertEqual(data["gate"]["after"], 5)
        self.assertEqual(data["photos"], [])
        self.assertContains(response, 'id="gg"')
        self.assertContains(response, "js/guest-gate.js")
        self.assertIn("csrftoken", response.cookies)

    def test_unknown_kind_and_template_are_dropped(self):
        data = studio_data(self.client.get(reverse("core:studio_try") + "?kind=nope&format=zzz&template=<x>"))
        self.assertEqual(data["kind"], "poster")
        self.assertEqual(data["start"]["template"], "")

    @override_settings(GUEST_GATE_AFTER=3, GUEST_GATE_HARD=True)
    def test_gate_settings_reach_the_page(self):
        data = studio_data(self.client.get(reverse("core:studio_try")))
        self.assertEqual(data["gate"], {"after": 3, "hard": True})

    def test_nothing_is_stored_for_visitors(self):
        self.client.get(reverse("core:studio_try"))
        self.assertEqual(Project.objects.count(), 0)
        self.assertEqual(Poster.objects.count(), 0)

    def test_signed_in_people_go_to_their_own_studio(self):
        user = get_user_model().objects.create_user("a@example.com", "a@example.com", SIMPLE)
        self.client.force_login(user)
        response = self.client.get(reverse("core:studio_try") + "?kind=event&format=invite&event=wedding")
        self.assertRedirects(response, reverse("core:studio_start") + "?kind=event&format=invite&event=wedding",
                             fetch_redirect_response=False)

    def test_landing_templates_open_the_editor_directly(self):
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn("/studio/try/?kind=", html)
        self.assertNotIn("signup/?next=%2Fstudio%2Fnew", html)


class ModalAuthTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_start_free_opens_a_template_chooser(self):
        # DEC-049: "Start free" lets a visitor pick what to make; every pick opens the editor with no account.
        response = self.client.get(reverse("core:studio_try_choose"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("/studio/try/?kind=card&amp;format=card&amp;template=navy", html)
        self.assertIn("/studio/try/?kind=event&amp;format=invite&amp;event=wedding&amp;template=classic", html)
        self.assertIn('id="db-gallery"', html)
        self.assertNotIn("/accounts/signup/", html.split('<main', 1)[1])
        with self.assertNumQueries(0):
            self.client.get(reverse("core:studio_try_choose"))

    def test_signed_in_people_choose_on_their_dashboard(self):
        user = get_user_model().objects.create_user("chooser", password=STRONG)
        self.client.force_login(user)
        response = self.client.get(reverse("core:studio_try_choose"))
        self.assertRedirects(response, reverse("core:home") + "#templates", fetch_redirect_response=False)

    def test_signup_answers_the_window_with_json(self):
        response = self.client.post(reverse("signup"), {"name": "Neema Mushi", "email": "neema@example.com",
                                                        "password": STRONG}, HTTP_X_STUDIO_MODAL="1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})
        self.assertTrue(get_user_model().objects.filter(email="neema@example.com").exists())
        self.assertIn("_auth_user_id", self.client.session)

    def test_signup_errors_come_back_per_field(self):
        get_user_model().objects.create_user("taken@example.com", "taken@example.com", SIMPLE)
        response = self.client.post(reverse("signup"), {"name": "", "email": "taken@example.com", "password": "1"},
                                    HTTP_X_STUDIO_MODAL="1")
        self.assertEqual(response.status_code, 400)
        errors = response.json()["errors"]
        self.assertIn("name", errors)
        self.assertIn("email", errors)

    def test_login_answers_the_window_with_json(self):
        get_user_model().objects.create_user("b@example.com", "b@example.com", SIMPLE)
        ok = self.client.post(reverse("login"), {"username": "b@example.com", "password": SIMPLE}, HTTP_X_STUDIO_MODAL="1")
        self.assertEqual(ok.json(), {"ok": True})
        self.client.logout()
        bad = self.client.post(reverse("login"), {"username": "b@example.com", "password": "wrong"}, HTTP_X_STUDIO_MODAL="1")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("__all__", bad.json()["errors"])

    def test_normal_pages_still_redirect(self):
        response = self.client.post(reverse("signup"), {"name": "Asha", "email": "asha@example.com", "password": STRONG})
        self.assertEqual(response.status_code, 302)


class ClaimTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("c@example.com", "c@example.com", SIMPLE)

    def test_claim_needs_an_account(self):
        response = self.client.get(reverse("core:studio_claim") + "?kind=poster&format=square&local=dabc12345")
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_claim_makes_a_business_and_opens_the_device_design(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:studio_claim") + "?kind=poster&format=square&local=dabc12345")
        project = Project.objects.get(owner=self.user)
        location = response["Location"]
        self.assertTrue(location.startswith(reverse("creative_assets:design_new", args=[project.pk])))
        self.assertIn("local=dabc12345", location)
        self.assertIn("claim=1", location)
        data = studio_data(self.client.get(location))
        self.assertTrue(data["start"]["claim"])
        self.assertEqual(data["start"]["local"], "dabc12345")
        self.assertFalse(data["guest"])

    def test_claim_uses_their_latest_business(self):
        Project.objects.create(owner=self.user, name="Duka la Asha")
        self.client.force_login(self.user)
        self.client.get(reverse("core:studio_claim") + "?kind=flyer&format=a5")
        self.assertEqual(Project.objects.filter(owner=self.user).count(), 1)

    def test_bad_local_id_is_not_passed_on(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:studio_claim") + "?kind=poster&format=square&local=../x")
        self.assertNotIn("local=", response["Location"])
