from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import Group
from django.core import mail
from django.test import TestCase, override_settings


class PublicAccountAuthenticationTests(TestCase):
    password = "A-Long-Unique-Password-2026!"

    def test_registration_creates_only_research_evaluator_account(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "new_researcher",
                "email": "researcher@example.org",
                "password": self.password,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.get(username="new_researcher")
        self.assertTrue(user.check_password(self.password))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(list(user.groups.values_list("name", flat=True)), ["Research Evaluator"])

    def test_registered_research_evaluator_can_sign_in(self):
        self.client.post(
            "/api/auth/register/",
            {
                "username": "analyst_candidate",
                "email": "candidate@example.org",
                "password": self.password,
            },
            content_type="application/json",
        )
        response = self.client.post(
            "/api/auth/login/",
            {"username": "analyst_candidate", "password": self.password},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["authenticated"])
        self.assertIn("Research Evaluator", response.json()["roles"])

    def test_registration_rejects_duplicate_email(self):
        from django.contrib.auth import get_user_model
        get_user_model().objects.create_user(
            username="existing_user",
            email="taken@example.org",
            password=self.password,
        )
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "another_user",
                "email": "TAKEN@example.org",
                "password": self.password,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        FRONTEND_BASE_URL="https://sentinelai.example",
    )
    def test_password_reset_email_contains_single_use_reset_link(self):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user(
            username="reset_candidate",
            email="reset@example.org",
            password=self.password,
        )
        request_response = self.client.post(
            "/api/auth/password-reset/request/",
            {"email": user.email},
            content_type="application/json",
        )
        self.assertEqual(request_response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("If an active account uses that email", request_response.json()["detail"])

        link = next(
            line for line in mail.outbox[0].body.splitlines()
            if "password-reset=1" in line
        )
        params = parse_qs(urlparse(link).query)
        reset_response = self.client.post(
            "/api/auth/password-reset/confirm/",
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "password": "Another-Strong-Password-2026!",
            },
            content_type="application/json",
        )
        self.assertEqual(reset_response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("Another-Strong-Password-2026!"))

        replay_response = self.client.post(
            "/api/auth/password-reset/confirm/",
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "password": "Yet-Another-Password-2026!",
            },
            content_type="application/json",
        )
        self.assertEqual(replay_response.status_code, 400)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset_does_not_disclose_unknown_email(self):
        response = self.client.post(
            "/api/auth/password-reset/request/",
            {"email": "not-registered@example.org"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("If an active account uses that email", response.json()["detail"])
        self.assertEqual(len(mail.outbox), 0)
