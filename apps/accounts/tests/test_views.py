from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class SignupTests(TestCase):
    def signup(self, name="Neema Mushi", email="Neema@Duka.co.tz", password="Kilimanjaro-2026!"):
        return self.client.post(reverse("signup"),
                                {"name": name, "email": email, "password": password})

    def test_signup_creates_user_and_logs_in(self):
        response = self.signup()

        self.assertRedirects(response, reverse("projects:list"))
        user = get_user_model().objects.get()
        self.assertEqual(user.username, "neema@duka.co.tz")
        self.assertEqual(user.email, "neema@duka.co.tz")
        self.assertEqual((user.first_name, user.last_name), ("Neema", "Mushi"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_weak_password_is_rejected(self):
        response = self.signup(password="12345678")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.exists())
        self.assertContains(response, 'aria-invalid="true"')

    def test_password_like_the_name_is_rejected(self):
        response = self.signup(name="Kilimanjaro Tours", password="kilimanjaro")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.exists())

    def test_email_can_be_used_once(self):
        self.signup()
        self.client.logout()

        response = self.signup(email="neema@duka.co.tz")

        self.assertContains(response, "already exists")
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_page_uses_the_studio_form_not_the_django_one(self):
        response = self.client.get(reverse("signup"))

        self.assertNotContains(response, "150 characters or fewer")
        self.assertNotContains(response, "Password confirmation")
        self.assertContains(response, 'autocomplete="new-password"')
        self.assertContains(response, "data-reveal=")
        self.assertContains(response, "js/auth.js")

    def test_logged_in_user_is_redirected_away_from_signup(self):
        self.client.force_login(get_user_model().objects.create_user("juma", password="x-pass-123!"))

        response = self.client.get(reverse("signup"))

        self.assertRedirects(response, reverse("projects:list"))


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("juma", password="Correct-horse-9")

    def test_login_with_email_works(self):
        self.user.email = "juma@duka.co.tz"
        self.user.save()

        response = self.client.post(
            reverse("login"), {"username": "JUMA@duka.co.tz", "password": "Correct-horse-9"}
        )

        self.assertRedirects(response, reverse("projects:list"))

    def test_unknown_email_fails_like_a_wrong_password(self):
        response = self.client.post(
            reverse("login"), {"username": "nobody@duka.co.tz", "password": "Correct-horse-9"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse("login"), {"username": "juma", "password": "Correct-horse-9"}
        )

        self.assertRedirects(response, reverse("projects:list"))

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(reverse("login"), {"username": "juma", "password": "wrong"})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_ignores_external_next_url(self):
        response = self.client.post(
            reverse("login") + "?next=https://evil.example/",
            {"username": "juma", "password": "Correct-horse-9", "next": "https://evil.example/"},
        )

        self.assertRedirects(response, reverse("projects:list"))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("core:home"))
        self.assertNotIn("_auth_user_id", self.client.session)
