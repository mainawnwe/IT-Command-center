from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from .models import *
class Flow(APITestCase):
    def test_flow(self):
        u = User.objects.create_superuser("it", password="x")
        self.client.force_authenticate(u)
        b, p = Branch.objects.create(name="B1"), Person.objects.create(name="Aye", department="HR")
        i = Item.objects.create(tag="LT-1", category="Laptop", status="In store")
        r = self.client.post("/api/movements/", {"item": i.id, "kind": "Stock out", "to_person": p.id, "when": "2026-12-23T10:00Z", "reason": "new staff", "authorized_by": "Manager", "handed_over_by": "IT"})
        self.assertEqual(r.status_code, 201, r.data)
        i.refresh_from_db()
        self.assertEqual((i.status, i.holder), ("In use", p))
        r = self.client.post("/api/repairs/", {"item": i.id, "branch": b.id, "error": "no power", "status": "Sent", "recipient": u.id})
        self.assertEqual(r.status_code, 201, r.data)
        confirm = self.client.post(f"/api/repairs/{r.data['id']}/confirm/")
        self.assertEqual(confirm.status_code, 200)
        self.assertEqual(confirm.data["received_by"], u.username)
        repair = Repair.objects.get(pk=r.data["id"])
        self.assertEqual(repair.received_by, u)
        self.assertTrue(self.client.get("/api/search/?q=aye laptop").data)
        self.assertEqual(self.client.get("/api/meta/").status_code, 200)
        r = self.client.post("/api/devices/", {"name": "FW1", "category": "Firewall", "condition": "Working", "specs": {"VPN": "yes"}}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        for f in ("xlsx", "docx", "txt", "csv"):
            self.assertEqual(self.client.get(f"/api/export/devices/?fmt={f}").status_code, 200)
        s = Stock.objects.create(name="RJ45", unit="pcs")
        t = {"stock": s.id, "date": "2026-12-23", "reason": "x", "authorized_by": "M"}
        self.assertEqual(self.client.post("/api/stocktxns/", {**t, "kind": "In", "quantity": 100}).status_code, 201)
        self.assertEqual(self.client.post("/api/stocktxns/", {**t, "kind": "Out", "quantity": 101}).status_code, 400)
        self.client.force_authenticate(User.objects.create_user("audit", is_staff=True))
        self.assertEqual(self.client.get("/api/items/").status_code, 200)
        self.assertEqual(self.client.post("/api/stocktxns/", {**t, "kind": "Out", "quantity": 1}).status_code, 403)
        self.assertEqual(self.client.get(f"/api/items/{i.id}/timeline/").status_code, 200)

class Security(APITestCase):
    def test_approval_scope_audit(self):
        from django.contrib.auth.models import Group
        a, b = Branch.objects.create(name="A"), Branch.objects.create(name="B")
        mgr = User.objects.create_superuser("boss", password="x")
        u = User.objects.create_user("clerk", password="x", is_staff=True)
        u.groups.add(Group.objects.get_or_create(name="Storekeeper")[0])
        Profile.objects.create(user=u, branch=a)
        Item.objects.create(tag="B-1", category="Laptop", status="In store", branch=b)
        self.client.force_authenticate(u)
        self.assertEqual(self.client.get("/api/items/").data, [])
        self.assertEqual(self.client.get("/api/search/?q=B-1").data, [])
        r = self.client.post("/api/purchases/", {"title": "UPS", "quantity": 1, "branch": b.id, "justification": "old"})
        self.assertEqual(r.status_code, 403)
        r = self.client.post("/api/purchases/", {"title": "UPS", "quantity": 1, "branch": a.id, "justification": "old"})
        self.assertEqual(r.status_code, 201)
        url = f"/api/purchases/{r.data['id']}/step/"
        self.assertEqual(self.client.post(url, {"to": "Approved"}).status_code, 403)
        self.client.force_authenticate(mgr)
        self.client.patch(f"/api/purchases/{r.data['id']}/", {"quantity": 2})
        self.assertIn("1 -> 2", History.objects.filter(action="Changed").get().changes)
        self.assertEqual(self.client.post(url, {"to": "Approved"}).status_code, 200)
        i = Item.objects.get(tag="B-1")
        self.assertEqual(self.client.get(f"/api/items/{i.id}/qr/").status_code, 200)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api-auth/login/").status_code, 200)

class Map(APITestCase):
    def test_ports_and_position(self):
        self.client.force_authenticate(User.objects.create_superuser("n", password="x"))
        d = Device.objects.create(name="SW1", category="Switch", condition="Working")
        url = f"/api/devices/{d.id}/"
        self.assertEqual(self.client.post(url + "make_ports/", {"count": 8}).status_code, 200)
        self.assertEqual(Port.objects.filter(device=d).count(), 8)
        self.client.post(url + "place/", {"x": 200, "y": 150})
        d.refresh_from_db()
        self.assertEqual((d.pos_x, d.pos_y), (200, 150))
        self.assertEqual(self.client.get("/api/ports/").status_code, 200)

class Demo(APITestCase):
    def test_demo_add_and_clear(self):
        from django.core.management import call_command
        from django.test import override_settings
        with override_settings(DEBUG=True):
            call_command("demo", verbosity=0)
            self.assertEqual(Port.objects.count(), 96)
            call_command("demo", clear=True)
        self.assertFalse(Device.objects.exists() or Branch.objects.exists())
