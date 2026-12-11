import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from api.models import MpesaPayment, Subscription
from api.mpesa import _activate_subscription, normalize_phone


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
        annual = next(plan for plan in response.json()["plans"] if plan["code"] == "researcher_annual")
        self.assertEqual(annual["amount"], 5000)
        self.assertEqual(annual["interval"], "12 months")
        self.assertEqual(annual["savings"], 1000)


    def test_annual_plan_grants_365_days_after_verified_payment(self):
        payment = MpesaPayment.objects.create(
            user=self.user,
            plan_code="researcher_annual",
            amount=5000,
            phone_number="254712345678",
            status=MpesaPayment.Status.PAID,
            mpesa_receipt_number="ANNUAL123",
        )
        _activate_subscription(payment)
        subscription = Subscription.objects.get(user=self.user)
        self.assertEqual(subscription.plan_code, "researcher_annual")
        self.assertEqual(subscription.status, Subscription.Status.ACTIVE)
        self.assertEqual((subscription.expires_at - subscription.starts_at).days, 365)
        self.assertEqual(subscription.last_payment, payment)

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
        mock_query.assert_called_once()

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
