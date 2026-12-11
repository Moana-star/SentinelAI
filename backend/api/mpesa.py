"""Safaricom Daraja STK Push and subscription billing.

All payment amounts and plan entitlements are server-controlled. A subscription is
activated only after a successful provider callback has been checked with STK Query.
"""
import base64
import json
import logging
import os
import re
import secrets
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from .models import AuditEvent, MpesaPayment, Subscription
from .permissions import IsResearchRole

logger = logging.getLogger(__name__)

PLANS = {
    "researcher_monthly": {
        "name": "Researcher Monthly",
        "amount": 500,
        "currency": "KES",
        "duration_days": 30,
        "interval": "30 days",
    },
    "researcher_annual": {
        "name": "Researcher Annual",
        "amount": 5000,
        "currency": "KES",
        "duration_days": 365,
        "interval": "12 months",
    },
}


class PaymentConfigurationError(Exception):
    pass


def _config():
    environment = os.getenv("DARAJA_ENVIRONMENT", "sandbox").strip().lower()
    if environment not in {"sandbox", "production"}:
        raise PaymentConfigurationError("DARAJA_ENVIRONMENT must be sandbox or production.")
    base_url = (
        "https://sandbox.safaricom.co.ke"
        if environment == "sandbox"
        else "https://api.safaricom.co.ke"
    )
    values = {
        "base_url": base_url,
        "consumer_key": os.getenv("DARAJA_CONSUMER_KEY", "").strip(),
        "consumer_secret": os.getenv("DARAJA_CONSUMER_SECRET", "").strip(),
        "shortcode": os.getenv("DARAJA_SHORTCODE", "174379" if environment == "sandbox" else "").strip(),
        "passkey": os.getenv("DARAJA_PASSKEY", "").strip(),
        "callback_url": os.getenv("DARAJA_CALLBACK_URL", "").strip(),
        "callback_token": os.getenv("DARAJA_CALLBACK_TOKEN", "").strip(),
    }
    missing = [key for key in ("consumer_key", "consumer_secret", "shortcode", "passkey", "callback_url", "callback_token") if not values[key]]
    if missing:
        raise PaymentConfigurationError(
            "Daraja is not configured. Add the required DARAJA_* environment variables in Vercel."
        )
    if not values["callback_url"].startswith("https://"):
        raise PaymentConfigurationError("DARAJA_CALLBACK_URL must be a public HTTPS URL.")
    return values


def _request_json(url, *, method="GET", payload=None, headers=None, basic_auth=None):
    request_headers = {"Accept": "application/json", **(headers or {})}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    if basic_auth:
        raw = f"{basic_auth[0]}:{basic_auth[1]}".encode("utf-8")
        request_headers["Authorization"] = "Basic " + base64.b64encode(raw).decode("ascii")
    request = Request(url, data=data, headers=request_headers, method=method)
    try:
        with urlopen(request, timeout=20) as response:  # nosec B310 - URL host is restricted to Safaricom sandbox/production constants.
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        detail = ""
        if isinstance(exc, HTTPError):
            try:
                detail = exc.read().decode("utf-8")[:500]
            except Exception:
                detail = ""
        logger.warning("Daraja request failed: %s %s", type(exc).__name__, detail)
        raise RuntimeError("Safaricom Daraja could not complete the request. Check the sandbox credentials and try again.") from exc


def _access_token(config):
    query = urlencode({"grant_type": "client_credentials"})
    data = _request_json(
        f"{config['base_url']}/oauth/v1/generate?{query}",
        basic_auth=(config["consumer_key"], config["consumer_secret"]),
    )
    token = data.get("access_token")
    if not token:
        raise RuntimeError("Safaricom did not return an access token.")
    return token


def normalize_phone(value):
    phone = re.sub(r"[\s()+-]", "", str(value or ""))
    if phone.startswith("0"):
        phone = "254" + phone[1:]
    elif phone.startswith("+254"):
        phone = phone[1:]
    elif re.fullmatch(r"[17]\d{8}", phone):
        phone = "254" + phone
    if not re.fullmatch(r"254[17]\d{8}", phone):
        raise ValueError("Enter a valid Kenyan M-Pesa number, for example 0712345678 or 254712345678.")
    return phone


def _timestamp_and_password(config):
    timestamp = timezone.localtime().strftime("%Y%m%d%H%M%S")
    raw = f"{config['shortcode']}{config['passkey']}{timestamp}".encode("utf-8")
    password = base64.b64encode(raw).decode("ascii")
    return timestamp, password


def _stk_query(config, token, checkout_request_id):
    timestamp, password = _timestamp_and_password(config)
    return _request_json(
        f"{config['base_url']}/mpesa/stkpushquery/v1/query",
        method="POST",
        headers={"Authorization": f"Bearer {token}"},
        payload={
            "BusinessShortCode": config["shortcode"],
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id,
        },
    )


@api_view(["GET"])
@permission_classes([IsResearchRole])
def billing_summary(request):
    subscription = Subscription.objects.filter(user=request.user).first()
    if subscription and subscription.status == Subscription.Status.ACTIVE and subscription.expires_at and subscription.expires_at <= timezone.now():
        subscription.status = Subscription.Status.EXPIRED
        subscription.save(update_fields=["status", "updated_at"])
    payments = MpesaPayment.objects.filter(user=request.user).order_by("-created_at")[:10]
    return Response({
        "plans": [
            {"code": "free", "name": "Community", "amount": 0, "currency": "KES", "interval": "Free"},
            {"code": "researcher_monthly", "name": "Researcher Monthly", "amount": 500, "currency": "KES", "interval": "30 days"},
            {"code": "researcher_annual", "name": "Researcher Annual", "amount": 5000, "currency": "KES", "interval": "12 months", "savings": 1000},
        ],
        "subscription": {
            "plan": subscription.plan_code,
            "status": subscription.status,
            "starts_at": subscription.starts_at,
            "expires_at": subscription.expires_at,
        } if subscription else {
            "plan": "free", "status": "active", "starts_at": None, "expires_at": None,
        },
        "payments": [{
            "id": str(item.id),
            "plan": item.plan_code,
            "amount": item.amount,
            "currency": "KES",
            "phone_number": item.phone_number,
            "status": item.status,
            "receipt": item.mpesa_receipt_number,
            "result_description": item.result_description,
            "created_at": item.created_at,
            "paid_at": item.paid_at,
        } for item in payments],
    })


@api_view(["POST"])
@permission_classes([IsResearchRole])
@throttle_classes([UserRateThrottle])
def initiate_mpesa_payment(request):
    plan_code = str(request.data.get("plan", "")).strip()
    plan = PLANS.get(plan_code)
    if not plan:
        return Response({"detail": "Choose an available SentinelAI subscription plan."}, status=400)
    try:
        phone = normalize_phone(request.data.get("phone_number"))
        config = _config()
        token = _access_token(config)
    except (ValueError, PaymentConfigurationError, RuntimeError) as exc:
        return Response({"detail": str(exc)}, status=400 if isinstance(exc, (ValueError, PaymentConfigurationError)) else 503)

    payment = MpesaPayment.objects.create(
        user=request.user,
        plan_code=plan_code,
        amount=plan["amount"],
        phone_number=phone,
        status=MpesaPayment.Status.INITIATING,
    )
    timestamp, password = _timestamp_and_password(config)
    payload = {
        "BusinessShortCode": config["shortcode"],
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": plan["amount"],
        "PartyA": phone,
        "PartyB": config["shortcode"],
        "PhoneNumber": phone,
        "CallBackURL": config["callback_url"],
        "AccountReference": "SENTINELAI",
        "TransactionDesc": "SentinelAI plan",
    }
    try:
        response_data = _request_json(
            f"{config['base_url']}/mpesa/stkpush/v1/processrequest",
            method="POST",
            headers={"Authorization": f"Bearer {token}"},
            payload=payload,
        )
        if str(response_data.get("ResponseCode")) != "0" or not response_data.get("CheckoutRequestID"):
            raise RuntimeError(response_data.get("errorMessage") or response_data.get("ResponseDescription") or "Safaricom did not accept the STK Push request.")
        payment.merchant_request_id = str(response_data.get("MerchantRequestID", ""))[:100]
        payment.checkout_request_id = response_data["CheckoutRequestID"]
        payment.status = MpesaPayment.Status.PENDING
        payment.result_description = str(response_data.get("CustomerMessage") or "STK Push sent. Complete the prompt on your phone.")[:500]
        payment.save(update_fields=["merchant_request_id", "checkout_request_id", "status", "result_description", "updated_at"])
    except Exception as exc:
        payment.status = MpesaPayment.Status.FAILED
        payment.result_description = str(exc)[:500]
        payment.save(update_fields=["status", "result_description", "updated_at"])
        return Response({"detail": payment.result_description}, status=503)

    return Response({
        "payment_id": str(payment.id),
        "status": payment.status,
        "message": "M-Pesa payment prompt sent. Enter your PIN on your phone to authorise the payment.",
    }, status=status.HTTP_202_ACCEPTED)


def _activate_subscription(payment):
    now = timezone.now()
    subscription = Subscription.objects.select_for_update().filter(user=payment.user).first()
    if subscription and subscription.status == Subscription.Status.ACTIVE and subscription.expires_at and subscription.expires_at > now:
        starts_at = subscription.starts_at
        expires_at = subscription.expires_at + timedelta(days=PLANS[payment.plan_code]["duration_days"])
    else:
        starts_at = now
        expires_at = now + timedelta(days=PLANS[payment.plan_code]["duration_days"])
    if subscription is None:
        subscription = Subscription(user=payment.user)
    subscription.plan_code = payment.plan_code
    subscription.status = Subscription.Status.ACTIVE
    subscription.starts_at = starts_at
    subscription.expires_at = expires_at
    subscription.last_payment = payment
    subscription.save()
    AuditEvent.objects.create(
        actor=payment.user,
        action=AuditEvent.Action.CREATE,
        entity_type="Subscription",
        entity_id=str(subscription.pk),
        summary=f"Activated {PLANS[payment.plan_code]['name']} subscription",
        metadata={"payment_id": str(payment.pk), "amount": payment.amount, "receipt": payment.mpesa_receipt_number},
    )


@csrf_exempt
@require_POST
def mpesa_callback(request, token):
    """Receive Daraja callback; verify successful STK transactions before activation."""
    try:
        config = _config()
        if not secrets.compare_digest(token, config["callback_token"]):
            return JsonResponse({"ResultCode": 1, "ResultDesc": "Not authorised"}, status=403)
        body = json.loads(request.body.decode("utf-8"))
        callback = body.get("Body", {}).get("stkCallback", {})
        checkout_id = str(callback.get("CheckoutRequestID", "")).strip()
        if not checkout_id:
            return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback received"})
        with transaction.atomic():
            payment = MpesaPayment.objects.select_for_update().filter(checkout_request_id=checkout_id).first()
            if payment is None or payment.status == MpesaPayment.Status.PAID:
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback acknowledged"})
            result_code = str(callback.get("ResultCode", ""))
            payment.callback_data = body
            payment.result_code = result_code[:32]
            payment.result_description = str(callback.get("ResultDesc", ""))[:500]
            if result_code != "0":
                payment.status = MpesaPayment.Status.FAILED
                payment.save(update_fields=["callback_data", "result_code", "result_description", "status", "updated_at"])
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback acknowledged"})

            metadata = {
                str(item.get("Name")): item.get("Value")
                for item in callback.get("CallbackMetadata", {}).get("Item", [])
                if isinstance(item, dict) and item.get("Name")
            }
            try:
                callback_amount = int(float(metadata.get("Amount", -1)))
                callback_phone = normalize_phone(metadata.get("PhoneNumber", ""))
            except (TypeError, ValueError):
                callback_amount, callback_phone = -1, ""
            if callback_amount != payment.amount or callback_phone != payment.phone_number:
                payment.status = MpesaPayment.Status.FAILED
                payment.result_description = "Callback details did not match the original payment request."
                payment.save(update_fields=["callback_data", "result_code", "result_description", "status", "updated_at"])
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback acknowledged"})

            try:
                access_token = _access_token(config)
                query_result = _stk_query(config, access_token, checkout_id)
            except Exception:
                logger.exception("Daraja STK Query verification failed for payment %s", payment.pk)
                payment.status = MpesaPayment.Status.PENDING
                payment.result_description = "Payment callback received; provider verification is still pending."
                payment.save(update_fields=["callback_data", "result_code", "result_description", "status", "updated_at"])
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback acknowledged"})

            if str(query_result.get("ResultCode")) != "0":
                payment.status = MpesaPayment.Status.FAILED
                payment.result_description = str(query_result.get("ResultDesc") or "Safaricom did not confirm the payment.")[:500]
                payment.save(update_fields=["callback_data", "result_code", "result_description", "status", "updated_at"])
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback acknowledged"})

            payment.status = MpesaPayment.Status.PAID
            payment.mpesa_receipt_number = str(metadata.get("MpesaReceiptNumber", ""))[:32]
            payment.paid_at = timezone.now()
            payment.result_description = "Payment verified by Safaricom."
            payment.save(update_fields=["callback_data", "result_code", "result_description", "status", "mpesa_receipt_number", "paid_at", "updated_at"])
            _activate_subscription(payment)
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback processed"})
    except Exception:
        logger.exception("Unexpected SentinelAI M-Pesa callback error")
        # Acknowledge receipt to avoid repeated callbacks; never grant access on an error.
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback received"})


@api_view(["GET"])
@permission_classes([IsResearchRole])
def payment_status(request, payment_id):
    payment = MpesaPayment.objects.filter(id=payment_id, user=request.user).first()
    if payment is None:
        return Response({"detail": "Payment not found."}, status=404)
    return Response({
        "id": str(payment.id),
        "status": payment.status,
        "receipt": payment.mpesa_receipt_number,
        "result_description": payment.result_description,
    })
