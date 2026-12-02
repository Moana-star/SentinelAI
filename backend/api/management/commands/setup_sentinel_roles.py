from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create the standard SentinelAI role groups."

    def handle(self, *args, **options):
        for name in ("Administrator", "Security Analyst", "Research Evaluator"):
            _, created = Group.objects.get_or_create(name=name)
            action = "Created" if created else "Already exists"
            self.stdout.write(f"{action}: {name}")
