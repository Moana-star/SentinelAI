import hashlib
import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from api.models import NetworkSensor


class Command(BaseCommand):
    help = "Register a network sensor and print its one-time bearer token."

    def add_arguments(self, parser):
        parser.add_argument("--owner", required=True, help="Existing SentinelAI username.")
        parser.add_argument("--name", required=True, help="Human-readable sensor name.")

    def handle(self, *args, **options):
        owner_name = options["owner"].strip()
        name = options["name"].strip()
        if not name or len(name) > 120:
            raise CommandError("Sensor name must contain 1 to 120 characters.")
        owner = get_user_model().objects.filter(username=owner_name, is_active=True).first()
        if owner is None:
            raise CommandError("The specified active owner account does not exist.")
        token = secrets.token_urlsafe(48)
        sensor = NetworkSensor.objects.create(
            owner=owner,
            name=name,
            token_sha256=hashlib.sha256(token.encode("utf-8")).hexdigest(),
        )
        self.stdout.write(self.style.SUCCESS(f"Registered sensor {sensor.pk} for {owner.get_username()}."))
        self.stdout.write("Save this token in the sensor host's secret environment now; it cannot be retrieved later:")
        self.stdout.write(token)
