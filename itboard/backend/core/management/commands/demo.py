from datetime import timedelta
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from core.models import *

class Command(BaseCommand):
    help = "Add example data (all marked DEMO). Use --clear to remove it."
    def add_arguments(self, p): p.add_argument("--clear", action="store_true")
    @transaction.atomic
    def handle(self, *a, clear, **k):
        if not settings.DEBUG: raise CommandError("Demo data is for test machines only.")
        mine = Branch.objects.filter(name__startswith="DEMO ")
        if clear:
            Incident.objects.filter(title__startswith="DEMO ").delete()
            Repair.objects.filter(branch__in=mine).delete()
            PurchaseRequest.objects.filter(branch__in=mine).delete()
            StockTxn.objects.filter(stock__name__startswith="DEMO ").delete()
            Stock.objects.filter(name__startswith="DEMO ").delete()
            Device.objects.filter(branch__in=mine).update(connected_to=None, backup_link=None)
            Device.objects.filter(branch__in=mine).delete()
            Item.objects.filter(tag__startswith="DEMO-").delete()
            Person.objects.filter(branch__in=mine).delete()
            mine.delete()
            return self.stdout.write("Demo data removed.")
        if mine.exists(): raise CommandError("Demo data already exists. Run: demo --clear")
        today = timezone.localdate()
        for b, name in enumerate(["Yangon", "Mandalay", "Nay Pyi Taw", "Taunggyi"], 1):
            br = Branch.objects.create(name=f"DEMO {name}")
            def dev(n, cat, up, online=True, condition="Working"):
                return Device.objects.create(name=f"{name[:3].upper()}-{n}", category=cat, branch=br, connected_to=up, online=online, condition=condition, ip_address=f"10.{b}.0.{Device.objects.filter(branch=br).count() + 1}")
            fw = dev("FW", "Firewall", dev("ISP", "ISP", None))
            sw = dev("SW", "Switch", fw)
            dev("SRV", "Server", sw); dev("AP", "Access point", sw, online=b != 2)
            dev("NVR", "NVR", sw, condition="Broken - repairable" if b == 3 else "Working")
            for n in range(1, 25):
                Port.objects.create(device=sw, number=str(n), status="Up" if n <= 9 else "Disabled" if n > 22 else "Down", vlan="10" if n < 6 else "20", speed="1 Gbps",
                    mac=f"02:00:00:00:{b:02d}:{n:02d}" if n <= 9 else "", ip=f"10.{b}.20.{n}" if n <= 9 else None, description=f"Example PC {n}" if n <= 9 else "")
            person = Person.objects.create(name=f"Demo User {b}", department="Finance", position="Officer", branch=br)
            pc = Item.objects.create(tag=f"DEMO-LT-{b}", category="Laptop", brand="Example", status="In use", branch=br, holder=person, price=900, purchase_date=today - timedelta(days=60 * b), warranty_until=today + timedelta(days=40 * b))
            Repair.objects.create(item=pc, branch=br, error="Example: battery fault", estimated_cost=40 * b, status="In repair")
            Incident.objects.create(title=f"DEMO VPN problem {name}", branch=br, reported_by=person, priority="High", status="Open" if b % 2 else "Resolved")
            PurchaseRequest.objects.create(title="DEMO UPS battery", branch=br, quantity=2, estimated_cost=150, justification="Example request")
        s = Stock.objects.create(name="DEMO RJ45 connector", unit="pcs", minimum=50)
        for kind, q in (("In", 100), ("Out", 60)):
            StockTxn.objects.create(stock=s, kind=kind, quantity=q, date=today, reason="Example", authorized_by="Demo manager")
        self.stdout.write("Demo data added.")
