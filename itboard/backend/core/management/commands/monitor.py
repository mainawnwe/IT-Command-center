import os, shutil, subprocess, time
from django.core.management import call_command
from django.core.management.base import BaseCommand
from core.models import Device, Port

def walk(ip, community, oid):
    r = subprocess.run(["snmpwalk", "-v2c", "-c", community, "-t", "2", "-r", "1", "-Oqne", ip, oid], capture_output=True, text=True, timeout=30)
    rows = (line.split(" ", 1) for line in r.stdout.splitlines() if " " in line)
    return {k.rsplit(".", 1)[1]: v.strip().strip('"') for k, v in rows} if r.returncode == 0 else {}

class Command(BaseCommand):
    help = "Ping devices; read port status by SNMP when SNMP_COMMUNITY is set"
    def add_arguments(self, p): p.add_argument("--loop", type=int, default=0, help="repeat every N seconds")
    def handle(self, *a, loop, **k):
        community = os.getenv("SNMP_COMMUNITY")
        while True:
            call_command("ping")
            if community and shutil.which("snmpwalk"):
                for d in Device.objects.filter(online=True, removed=False, category__in=["Switch", "Router", "Firewall"]).exclude(ip_address=None):
                    try:
                        names = walk(d.ip_address, community, "1.3.6.1.2.1.31.1.1.1.1")
                        states = walk(d.ip_address, community, "1.3.6.1.2.1.2.2.1.8")
                    except subprocess.TimeoutExpired:
                        continue
                    for i, name in names.items():
                        up = states.get(i) in ("1", "up")
                        Port.objects.update_or_create(device=d, number=name[:40], defaults={"status": "Up" if up else "Down"})
                    self.stdout.write(f"{d.name}: {len(names)} ports read")
            if not loop: break
            time.sleep(loop)
