import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from api.models import MpesaPayment, Subscription
from api.mpesa import normalize_phone


class MpesaBillingTests(TestCase):
    password = "A-Long-Unique-Password-2026!"

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="billing_researcher",
            email="billing@example.org",
            password=self.password,
        )
        group, _ = Group.objects.get_or_create(name="Research Evaluator")
        self.user.groups.add(group)
        self.client.force_login(self.user)

    def test_phone_number_normalisation(self):
        self.assertEqual(normalize_phone("0712 345 678"), "254712345678")
        self.assertEqual(normalize_phone("+254712345678"), "254712345678")
        self.assertEqual(normalize_phone("254112345678"), "254112345678")
        with self.assertRaises(ValueError):
            normalize_phone("12345")

    def test_billing_summary_defaults_to_free_plan(self):
        response = self.client.get("/api/billing/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["subscription"]["plan"], "free")
        self.assertEqual(response.json()["plans"][1]["amount"], 500)

    @patch("api.mpesa._request_json")
    @patch("api.mpesa._access_token", return_value="sandbox-access-token")
    @patch("api.mpesa._config")
    def test_stk_push_uses_server_defined_amount_and_persists_checkout(
        self, mock_config, mock_token, mock_request
    ):
        mock_config.return_value = {
            "base_url": "https://sandbox.safaricom.co.ke",
            "consumer_key": "test-key",
            "consumer_secret": "test-secret",
            "shortcode": "174379",
            "passkey": "test-passkey",
            "callback_url": "https://example.org/callback/test-token/",
            "callback_token": "test-token",
        }
        mock_request.return_value = {
            "ResponseCode": "0",
            "MerchantRequestID": "merchant-1",
            "CheckoutRequestID": "checkout-1",
            "CustomerMessage": "Success. Request accepted for processing",
        }

        response = self.client.post(
            "/api/payments/mpesa/stk-push/",
            data=json.dumps({"plan": "researcher_monthly", "phone_number": "0712345678", "amount": 1}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 202)
        payment = MpesaPayment.objects.get(checkout_request_id="checkout-1")
        self.assertEqual(payment.amount, 500)
        self.assertEqual(payment.phone_number, "254712345678")
        self.assertEqual(payment.status, MpesaPayment.Status.PENDING)
        payload = mock_request.call_args.kwargs["payload"]
        self.assertEqual(payload["Amount"], 500)
        self.assertEqual(payload["PartyA"], "254712345678")

    @patch("api.mpesa._stk_query", return_value={"ResultCode": "0", "ResultDesc": "The service request is processed successfully."})
    @patch("api.mpesa._access_token", return_value="sandbox-access-token")
    @patch("api.mpesa._config")
    def test_success_callback_verifies_payment_and_activates_subscription(
        self, mock_config, mock_token, mock_query
    ):
        mock_config.return_value = {
            "base_url": "https://sandbox.safaricom.co.ke",
            "consumer_key": "test-key",
            "consumer_secret": "test-secret",
            "shortcode": "174379",
            "passkey": "test-passkey",
            "callback_url": "https://example.org/callback/test-token/",
            "callback_token": "test-token",
        }
        payment = MpesaPayment.objects.create(
            user=self.user,
            plan_code="researcher_monthly",
            amount=500,
            phone_number="254712345678",
            checkout_request_id="checkout-success",
            status=MpesaPayment.Status.PENDING,
        )
        callback = {
            "Body": {
                "stkCallback": {
                    "CheckoutRequestID": "checkout-success",
                    "ResultCode": 0,
                    "ResultDesc": "The service request is processed successfully.",
                    "CallbackMetadata": {
                        "Item": [
                            {"Name": "Amount", "Value": 500},
                            {"Name": "MpesaReceiptNumber", "Value": "QWE1234567"},
                            {"Name": "PhoneNumber", "Value": 254712345678},
                        ]
                    },
                }
            }
        }

        response = self.client.post(
            "/api/payments/mpesa/callback/test-token/",
            data=json.dumps(callback),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, MpesaPayment.Status.PAID)
        self.assertEqual(payment.mpesa_receipt_number, "QWE1234567")
        subscription = Subscription.objects.get(user=self.user)
        self.assertEqual(subscription.plan_code, "researcher_monthly")
        self.assertEqual(subscription.status, Subscription.Status.ACTIVE)
        original_expiry = subscription.expires_at

        duplicate = self.client.post(
            "/api/payments/mpesa/callback/test-token/",
            data=json.dumps(callback),
            content_type="application/json",
        )
        self.assertEqual(duplicate.status_code, 200)
        subscription.refresh_from_db()
        self.assertEqual(subscription.expires_at, original_expiry)
        mock_query.assert_called_once()

    def test_payment_status_is_scoped_to_authenticated_owner(self):
        own_payment = MpesaPayment.objects.create(
            user=self.user,
            plan_code="researcher_monthly",
            amount=500,
            phone_number="254712345678",
            status=MpesaPayment.Status.PENDING,
        )
        other_user = get_user_model().objects.create_user(
            username="another_billing_user",
            email="another-billing@example.org",
            password=self.password,
        )
        other_payment = MpesaPayment.objects.create(
            user=other_user,
            plan_code="researcher_monthly",
            amount=500,
            phone_number="254712345678",
            status=MpesaPayment.Status.PENDING,
        )

        own_response = self.client.get(f"/api/payments/{own_payment.pk}/")
        other_response = self.client.get(f"/api/payments/{other_payment.pk}/")

        self.assertEqual(own_response.status_code, 200)
        self.assertEqual(own_response.json()["status"], MpesaPayment.Status.PENDING)
        self.assertEqual(other_response.status_code, 404)

    @patch("api.mpesa._config")
    def test_callback_rejects_invalid_callback_token(self, mock_config):
        mock_config.return_value = {
            "base_url": "https://sandbox.safaricom.co.ke",
            "consumer_key": "test-key",
            "consumer_secret": "test-secret",
            "shortcode": "174379",
            "passkey": "test-passkey",
            "callback_url": "https://example.org/callback/test-token/",
            "callback_token": "correct-token",
        }
        response = self.client.post(
            "/api/payments/mpesa/callback/wrong-token/",
            data=json.dumps({"Body": {"stkCallback": {}}}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
