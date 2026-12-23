import platform, subprocess
from django.core.management.base import BaseCommand
from core.models import Device
class Command(BaseCommand):
    help = "Ping every device with an IP address and update Active on network"
    def handle(self, *a, **k):
        flag = "-n" if platform.system() == "Windows" else "-c"
        for i in Device.objects.filter(removed=False).exclude(ip_address=None):
            i.online = subprocess.run(["ping", flag, "1", i.ip_address], capture_output=True, timeout=10).returncode == 0
            i.save(update_fields=["online"])
            self.stdout.write(f"{i.name} {i.ip_address} {'active' if i.online else 'inactive'}")
