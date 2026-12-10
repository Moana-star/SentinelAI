from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import cache, mail
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import AuditEvent, UserNotification


class EmailVerificationTests(APITestCase):
    @override_settings(
        REQUIRE_EMAIL_VERIFICATION=True,
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        DEFAULT_FROM_EMAIL="SentinelAI <test@example.invalid>",
        FRONTEND_BASE_URL="https://sentinelai-preview.example.invalid",
    )
    def test_registration_requires_single_use_email_verification(self):
        response = self.client.post("/api/auth/register/", {
            "username": "verify-user",
            "email": "verify-user@example.invalid",
            "password": "Long-Unique-Password-2026!",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["verification_required"])
        user = get_user_model().objects.get(username="verify-user")
        self.assertFalse(user.is_active)
        self.assertEqual(len(mail.outbox), 1)

        query = parse_qs(urlparse(next(line for line in mail.outbox[0].body.splitlines() if line.startswith("https://"))).query)
        verified = self.client.post("/api/auth/email/verify/", {
            "uid": query["uid"][0], "token": query["token"][0],
        }, format="json")
        self.assertEqual(verified.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        replay = self.client.post("/api/auth/email/verify/", {
            "uid": query["uid"][0], "token": query["token"][0],
        }, format="json")
        self.assertEqual(replay.status_code, 200)
        self.assertIn("already verified", replay.data["detail"])


class SuspiciousLoginMonitoringTests(APITestCase):
    def setUp(self):
        # DRF's anonymous login throttle uses the shared test cache; isolate this test class.
        cache.cache.clear()
        self.user = get_user_model().objects.create_user(
            username="login-monitor", email="login-monitor@example.invalid",
            password="Long-Unique-Password-2026!",
        )
        role, _ = Group.objects.get_or_create(name="Research Evaluator")
        self.user.groups.add(role)

    def test_failed_login_creates_privacy_preserving_security_audit_event(self):
        response = self.client.post("/api/auth/login/", {
            "username": self.user.username, "password": "incorrect-password",
        }, format="json")
        self.assertEqual(response.status_code, 401)
        event = AuditEvent.objects.get(summary="Failed sign-in attempt")
        self.assertEqual(event.actor, None)
        self.assertEqual(len(event.metadata["account_fingerprint"]), 64)
        self.assertNotIn(self.user.username, str(event.metadata))

    def test_new_network_sign_in_creates_audit_event_and_notification(self):
        first = self.client.post("/api/auth/login/", {
            "username": self.user.username, "password": "Long-Unique-Password-2026!",
        }, format="json", REMOTE_ADDR="198.51.100.10")
        self.assertEqual(first.status_code, 200)
        self.client.post("/api/auth/logout/", {}, format="json")
        second = self.client.post("/api/auth/login/", {
            "username": self.user.username, "password": "Long-Unique-Password-2026!",
        }, format="json", REMOTE_ADDR="203.0.113.20")
        self.assertEqual(second.status_code, 200)
        self.assertTrue(AuditEvent.objects.filter(
            actor=self.user, summary="Sign-in from a new network location"
        ).exists())
        self.assertTrue(UserNotification.objects.filter(
            user=self.user, category=UserNotification.Category.SECURITY,
            title="New sign-in location detected",
        ).exists())



class PasswordResetTests(APITestCase):
    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        DEFAULT_FROM_EMAIL="SentinelAI <test@example.invalid>",
        FRONTEND_BASE_URL="https://sentinelai-preview.example.invalid",
    )
    def test_password_reset_is_generic_and_token_is_single_use(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_str
        from django.utils.http import urlsafe_base64_decode

        user = get_user_model().objects.create_user(
            username="reset-user", email="reset-user@example.invalid",
            password="Old-Strong-Password-2026!",
        )
        cache.cache.clear()
        response = self.client.post(
            "/api/auth/password-reset/request/",
            {"email": "reset-user@example.invalid"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("If an active account", response.data["detail"])
        self.assertEqual(len(mail.outbox), 1)

        reset_url = next(
            line for line in mail.outbox[0].body.splitlines()
            if "password-reset=1" in line
        )
        query = parse_qs(urlparse(reset_url).query)
        uid, token = query["uid"][0], query["token"][0]
        self.assertEqual(force_str(urlsafe_base64_decode(uid)), str(user.pk))
        self.assertTrue(default_token_generator.check_token(user, token))

        confirmed = self.client.post(
            "/api/auth/password-reset/confirm/",
            {
                "uid": uid, "token": token,
                "password": "New-Strong-Password-2026!",
            },
            format="json",
        )
        self.assertEqual(confirmed.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("New-Strong-Password-2026!"))
        replay = self.client.post(
            "/api/auth/password-reset/confirm/",
            {
                "uid": uid, "token": token,
                "password": "Another-Strong-Password-2026!",
            },
            format="json",
        )
        self.assertEqual(replay.status_code, 400)

    def test_unknown_email_gets_same_password_reset_response(self):
        cache.cache.clear()
        response = self.client.post(
            "/api/auth/password-reset/request/",
            {"email": "nobody@example.invalid"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("If an active account", response.data["detail"])
        self.assertEqual(len(mail.outbox), 0)
