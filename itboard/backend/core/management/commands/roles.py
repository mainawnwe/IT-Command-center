from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from core.api import ROLES
class Command(BaseCommand):
    def handle(self, *a, **k):
        for name in ROLES: Group.objects.get_or_create(name=name)
        self.stdout.write("Roles ready: " + ", ".join(ROLES))
