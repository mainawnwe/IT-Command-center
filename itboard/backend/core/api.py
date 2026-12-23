import csv, io
from urllib.parse import quote
import qrcode
from qrcode.image.svg import SvgPathImage
from django.conf import settings
from django.http import HttpResponse
import docx, openpyxl
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE as ILLEGAL
from django.contrib.auth.models import User
from django.db import models as m, transaction
from django.http import FileResponse, Http404
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import serializers, viewsets
from rest_framework.permissions import BasePermission, IsAdminUser, SAFE_METHODS
from rest_framework.decorators import api_view, action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from . import models as M

MODELS = {"purchases": M.PurchaseRequest, "items": M.Item, "stocks": M.Stock, "stocktxns": M.StockTxn, "devices": M.Device, "ports": M.Port, "movements": M.Movement, "repairs": M.Repair, "people": M.Person, "branches": M.Branch,
          "vendors": M.Vendor, "software": M.Software, "databases": M.Database, "incidents": M.Incident,
          "documents": M.Document, "history": M.History}
LOCKED = {"repairs": ("received_at", "received_by"), "purchases": ("status", "requested_by", "decided_by", "decided_at", "decision_note")}

def show(obj, f):
    v = getattr(obj, f.name)
    if isinstance(f, m.FileField): return v.name
    if isinstance(f, m.DateTimeField) and v: return timezone.localtime(v).strftime("%Y-%m-%d %H:%M")
    return "" if v is None else str(v)
S_ = str.split
SPECS = {k: S_(v, "|") for keys, v in {
    "Laptop,Desktop,Tablet": "CPU|RAM|Storage|Graphics|Screen size|MAC address",
    "Server": "CPU|RAM|Disks|RAID|PSU|OS|Virtualization|Services",
    "HDD,SSD": "Capacity|Interface|Form factor|Speed",
    "RAM": "Capacity|DDR type|Speed", "CPU,Motherboard": "Socket|Chipset|Cores / speed",
    "PSU,UPS": "Wattage / VA|Battery|Runtime", "Monitor": "Size|Resolution|Ports",
    "Printer,Copier": "Print type|Toner model|Network IP",
    "Switch": "Ports|PoE|Speed|VLANs|Firmware", "Router,Firewall": "WAN ports|LAN ports|Throughput|VPN|Firmware|Licence expiry",
    "ISP": "Provider|Bandwidth|Public IP|Circuit ID|Support contact", "Access point": "SSID|Wi-Fi standard|Band",
    "Rack": "Size (U)|Used (U)", "NVR,DVR": "Channels|Disk capacity|Recording days", "CCTV camera": "Resolution|Lens|NVR channel",
    "Network cable,Fiber,Electrical cable,HDMI cable,VGA cable,Power cable,SATA cable": "Cable type|Length|Cores",
    "Door access,Access card,Fingerprint device": "Card / access type|Capacity",
}.items() for k in S_(keys, ",")}

def text(obj):
    d = {f.name: show(obj, f) for f in obj._meta.fields}
    if "specs" in d: d["specs"] = "; ".join(f"{k}: {v}" for k, v in (obj.specs or {}).items() if v)
    return d

ROLES = {"IT Manager": set(MODELS), "Storekeeper": {"purchases", "items", "stocks", "stocktxns", "movements", "vendors", "documents", "people"},
         "Technician": {"ports", "purchases", "repairs", "incidents", "devices", "software", "databases", "documents"}}

def role_access(key):
    class Access(BasePermission):
        def has_permission(self, request, view):
            u = request.user
            if not u.is_staff: return False
            return request.method in SAFE_METHODS or u.is_superuser or any(key in ROLES.get(g.name, ()) for g in u.groups.all())
    return Access

def limit(user):
    p = M.Profile.objects.filter(user=user).first()
    return None if user.is_superuser or not p else p.branch

def scoped(model, user):
    q, b = model.objects.all(), limit(user)
    if not b or model in (M.Vendor, M.Software, M.Stock): return q
    if model is M.Branch: return q.filter(pk=b.pk)
    if model is M.Port: return q.filter(device__branch=b)
    if model is M.Movement: return q.filter(m.Q(from_branch=b) | m.Q(to_branch=b))
    return q.filter(branch=b) if any(f.name == "branch" for f in model._meta.fields) else q.none()

def approver(u): return u.is_superuser or u.groups.filter(name="IT Manager").exists()
def record(user, what, key, o, changes=""):
    M.History.objects.create(user=user.username, action=what, record=f"{key} #{o.pk} {o}"[:200], changes=changes)

def make(key, model):
    class S(serializers.ModelSerializer):
        def to_representation(self, o):
            d = super().to_representation(o) | {"text": text(o)}
            if model is M.Stock: d["balance"] = o.balance()
            if model is M.Item: d["repairs"] = M.Repair.objects.filter(item=o).count()
            return d
        def validate(self, data):
            u = self.context["request"].user
            b = limit(u)
            if b:
                for v in data.values():
                    if isinstance(v, m.Model) and type(v) in MODELS.values() and not scoped(type(v), u).filter(pk=v.pk).exists():
                        raise PermissionDenied("That record belongs to another branch.")
                if any(f.name == "branch" for f in model._meta.fields): data["branch"] = b
                elif model not in (M.Movement, M.Port): raise PermissionDenied("Only head office can change this.")
            if model is M.StockTxn:
                if not data.get("quantity"): raise serializers.ValidationError("Quantity must be more than 0.")
                if data.get("kind") == "Out" and data["quantity"] > data["stock"].balance():
                    raise serializers.ValidationError("Not enough stock.")
            return data
        class Meta:
            pass
    S.Meta.model, S.Meta.fields, S.Meta.read_only_fields = model, "__all__", LOCKED.get(key, ())
    class V(viewsets.ModelViewSet):
        queryset, serializer_class = model.objects.all().order_by("-id"), S
        permission_classes = [role_access(key)]
        http_method_names = ["get", "head", "options"] + ([] if key in ("history", "movements", "stocktxns") else ["patch"]) + ([] if key == "history" else ["post"])
        def get_queryset(self): return scoped(model, self.request.user).order_by("-id")
        def log(self, what, o, changes=""): record(self.request.user, what, key, o, changes)
        @transaction.atomic
        def perform_create(self, s):
            if model is M.Movement:
                item = s.validated_data["item"]
                o = s.save(from_person=item.holder, from_branch=item.branch)
                back = o.kind == "Return to store"
                item.holder, item.branch = (None if back else o.to_person), o.to_branch or item.branch
                item.status = "In store" if back else "In use"
                if not back and not item.first_use_date: item.first_use_date = timezone.localdate(o.when)
                item.save()
            else:
                o = s.save(requested_by=self.request.user) if model is M.PurchaseRequest else s.save()
                if model is M.Repair: M.Item.objects.filter(pk=o.item_id).update(status="Under repair")
            self.log("Created", o)
        @transaction.atomic
        def perform_update(self, s):
            if model is M.PurchaseRequest and s.instance.status != "Pending":
                raise PermissionDenied("A decided request cannot be edited.")
            old = text(s.instance)
            o = s.save()
            self.log("Changed", o, "\n".join(f"{k}: {old[k] or '-'} -> {v or '-'}" for k, v in text(o).items() if old[k] != v))
    if model is M.Repair:
        def confirm(self, request, pk=None):
            o = self.get_object()
            if o.recipient_id != request.user.id: raise PermissionDenied("Only the designated recipient can confirm.")
            if not o.received_at:
                o.received_at, o.received_by, o.status = timezone.now(), request.user, "Received"
                o.save()
                self.log("Receipt confirmed", o)
            return Response({"ok": True, "received_by": o.received_by.username if o.received_by_id else None})
        V.confirm = action(detail=True, methods=["post"], permission_classes=[IsAdminUser])(confirm)
    if model is M.Device:
        def place(self, request, pk=None):
            o, d = self.get_object(), request.data
            if "removed" in d:
                o.removed = str(d["removed"]).lower() == "true"
                self.log("Removed from map" if o.removed else "Restored to map", o)
            if "x" in d:
                o.pos_x, o.pos_y = (int(d["x"]), int(d["y"])) if d["x"] else (None, None)
            o.save()
            return Response({"ok": True})
        V.place = action(detail=True, methods=["post"])(place)
        def make_ports(self, request, pk=None):
            o = self.get_object()
            if not role_access("ports")().has_permission(request, self): raise PermissionDenied()
            for n in range(1, min(int(request.data.get("count", 24)), 96) + 1):
                M.Port.objects.get_or_create(device=o, number=str(n))
            self.log("Ports created", o)
            return Response({"ok": True})
        V.make_ports = action(detail=True, methods=["post"])(make_ports)
    if model is M.PurchaseRequest:
        def step(self, request, pk=None):
            o, to = self.get_object(), request.data.get("to")
            need = {"Approved": "Pending", "Rejected": "Pending", "Received": "Approved"}
            if need.get(to) != o.status: raise PermissionDenied("This step is not allowed now.")
            if to != "Received":
                if not approver(request.user) or o.requested_by_id == request.user.id:
                    raise PermissionDenied("An IT Manager other than the requester must decide.")
                o.decided_by, o.decided_at, o.decision_note = request.user, timezone.now(), request.data.get("note", "")[:300]
            old, o.status = o.status, to
            o.save()
            self.log(to, o, f"status: {old} -> {to}")
            return Response({"ok": True})
        V.step = action(detail=True, methods=["post"])(step)
    if model is M.Item:
        def qr(self, request, pk=None):
            url = f"{settings.APP_URL}/?asset={quote(self.get_object().tag)}"
            return HttpResponse(qrcode.make(url, image_factory=SvgPathImage).to_string(), content_type="image/svg+xml")
        V.qr = action(detail=True)(qr)
    if model is M.Item:
        def timeline(self, request, pk=None):
            o = self.get_object()
            parts = {"Stock out and transfers": M.Movement, "Repairs": M.Repair, "Helpdesk tickets": M.Incident}
            return Response({"Purchase and record": [text(o)], **{n: [text(x) for x in scoped(c, request.user).filter(item=o).order_by("id")] for n, c in parts.items()}})
        V.timeline = action(detail=True)(timeline)
    return V

def kind(f):
    if isinstance(f, m.JSONField): return "specs"
    for cls, name in ((m.ForeignKey, "fk"), (m.FileField, "file"), (m.BooleanField, "bool"), (m.DateTimeField, "datetime-local"),
                      (m.DateField, "date"), (m.DecimalField, "number"), (m.IntegerField, "number"), (m.TextField, "textarea")):
        if isinstance(f, cls): return "select" if f.choices else name
    return "select" if f.choices else "text"

@ensure_csrf_cookie
@api_view(["GET"])
def meta(request):
    keys = {v: k for k, v in MODELS.items()} | {User: "users"}
    u = request.user
    return Response({"me": {"name": u.username, "approver": approver(u), "branch": str(limit(u) or "")}, "specs": SPECS, "users": [{"id": x.id, "name": x.username} for x in User.objects.filter(is_staff=True)],
        "models": {k: [{"name": f.name, "label": str(f.verbose_name).capitalize() if str(f.verbose_name).islower() else str(f.verbose_name),
            "type": kind(f), "choices": [c[0] for c in f.choices or []], "rel": keys.get(f.related_model),
            "required": not f.blank and kind(f) != "bool", "locked": f.name in LOCKED.get(k, ())}
            for f in mod._meta.fields if f.editable and not f.primary_key and not getattr(f, "auto_now_add", False)
            and not (k == "movements" and f.name.startswith("from_"))] for k, mod in MODELS.items() if k != "history"}})

@api_view(["GET"])
def search(request):
    words = request.GET.get("q", "").lower().split()
    out = []
    for key, model in MODELS.items():
        for o in scoped(model, request.user).iterator() if words else []:
            values = text(o)
            blob = " ".join(values.values()).lower()
            if all(w in blob for w in words):
                out.append({"type": key, "id": o.id, "summary": ", ".join(v for v in values.values() if v)[:220]})
    return Response(out[:100])

@api_view(["GET"])
def export(request, key):
    model = MODELS.get(key)
    if not model: raise Http404
    fmt, cat = request.GET.get("fmt", "xlsx"), request.GET.get("category")
    objs = scoped(model, request.user).order_by("id")
    if cat: objs = objs.filter(category=cat)
    heads = [str(f.verbose_name) for f in model._meta.fields]
    rows = [list(text(o).values()) for o in objs]
    out = io.BytesIO()
    if fmt == "xlsx":
        wb = openpyxl.Workbook()
        ws = wb.active
        for r in [heads] + rows:
            ws.append([ILLEGAL.sub("", v) for v in r])
            for c in ws[ws.max_row]: c.data_type = "s"
        wb.save(out)
    elif fmt == "docx":
        doc = docx.Document()
        doc.add_heading(key.title(), 1)
        for r in rows:
            doc.add_heading(ILLEGAL.sub("", r[1] or r[0]), 2)
            for h, v in zip(heads, r):
                if v: doc.add_paragraph(f"{h}: {ILLEGAL.sub('', v)}")
        doc.save(out)
    else:
        if fmt == "txt":
            body = "\n\n".join("\n".join(f"{h}: {v}" for h, v in zip(heads, r) if v) for r in rows)
        else:
            s = io.StringIO()
            safe = lambda v: "'" + v if v.startswith(("=", "+", "-", "@")) else v
            csv.writer(s).writerows([heads] + [[safe(v) for v in r] for r in rows])
            body, fmt = s.getvalue(), "csv"
        out.write(body.encode("utf-8-sig"))
    out.seek(0)
    return FileResponse(out, as_attachment=True, filename=f"{key}.{fmt}")

@api_view(["GET"])
def download(request, path):
    root = M.Document._meta.get_field("file").storage
    if ".." in path or not root.exists(path): raise Http404
    if limit(request.user) and not any(scoped(mod, request.user).filter(**{f.name: path}).exists()
            for mod in MODELS.values() for f in mod._meta.fields if isinstance(f, m.FileField)): raise Http404
    return FileResponse(root.open(path), as_attachment=True)
