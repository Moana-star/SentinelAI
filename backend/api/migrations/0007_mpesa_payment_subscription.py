"""Add M-Pesa payment records and user subscriptions."""
import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0006_expand_dataset_source_file_path"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="MpesaPayment",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("plan_code", models.CharField(max_length=64)),
                ("amount", models.PositiveIntegerField()),
                ("phone_number", models.CharField(max_length=12)),
                ("merchant_request_id", models.CharField(blank=True, max_length=100)),
                ("checkout_request_id", models.CharField(blank=True, max_length=100, null=True, unique=True)),
                ("mpesa_receipt_number", models.CharField(blank=True, max_length=32)),
                ("result_code", models.CharField(blank=True, max_length=32)),
                ("result_description", models.CharField(blank=True, max_length=500)),
                ("callback_data", models.JSONField(blank=True, default=dict)),
                ("status", models.CharField(choices=[("initiating", "Initiating"), ("pending", "Pending"), ("paid", "Paid"), ("failed", "Failed")], default="initiating", max_length=16)),
                ("paid_at", models.DateTimeField(blank=True, null=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sentinel_payments", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="mpesapayment",
            index=models.Index(fields=["user", "status", "created_at"], name="api_mpesa_user_status_idx"),
        ),
        migrations.CreateModel(
            name="Subscription",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("plan_code", models.CharField(default="free", max_length=64)),
                ("status", models.CharField(choices=[("active", "Active"), ("expired", "Expired"), ("cancelled", "Cancelled")], default="active", max_length=16)),
                ("starts_at", models.DateTimeField(blank=True, null=True)),
                ("expires_at", models.DateTimeField(blank=True, null=True)),
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("last_payment", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="subscriptions", to="api.mpesapayment")),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="sentinel_subscription", to=settings.AUTH_USER_MODEL)),
            ],
            options={"abstract": False},
        ),
    ]
