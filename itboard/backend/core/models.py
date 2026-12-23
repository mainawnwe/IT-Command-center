from django.db import models as m
def T(label=None, n=150, req=False): return m.CharField(label, max_length=n, blank=not req)
def X(label=None): return m.TextField(label, blank=True)
def D(label=None): return m.DateField(label, null=True, blank=True)
def DT(label=None): return m.DateTimeField(label, null=True, blank=True)
def N(label=None): return m.DecimalField(label, max_digits=14, decimal_places=2, null=True, blank=True)
def C(values, label=None): return m.CharField(label, max_length=60, choices=[(v, v) for v in values.split("|")])
def F(to, label=None, req=False, rel="+"): return m.ForeignKey(to, m.PROTECT, verbose_name=label, null=not req, blank=not req, related_name=rel)
def FILE(label): return m.FileField(label, upload_to="%Y/%m", blank=True)

class Branch(m.Model):
    name = T(req=True)
    def __str__(self): return self.name
class Vendor(m.Model):
    name, contact_person, phone, email, address = T(req=True), T(), T(), T(), X()
    services = X("What they supply / repair")
    authorized_repair = m.BooleanField("Authorized repair facility", default=False)
    def __str__(self): return self.name
class Person(m.Model):
    name, department, position = T(req=True), T(req=True), T()
    branch = F(Branch)
    def __str__(self): return f"{self.name} ({self.department})"
class Item(m.Model):
    tag = m.CharField("Asset ID", max_length=60, unique=True)
    category = C("Server|Laptop|Desktop|Tablet|Monitor|Keyboard|Mouse|Mouse pad|HDD|SSD|RAM|CPU|PSU|Motherboard|VGA cable|HDMI cable|Power cable|SATA cable|UPS|Printer|Copier|Router|Switch|Rack|Firewall|Access point|Network cable|Fiber|Splicer|Cleaver|Crimping tool|Wire stripper|RJ45 connector|Conduit / pipe|ELV|Electrical cable|CCTV camera|NVR|DVR|Wired phone|Fingerprint device|Door access|Access card|Other accessory")
    brand, manufacturer, model, serial = T(), T(), T(), T()
    specifications = X()
    quantity, unit = m.PositiveIntegerField(default=1), T("Unit (pcs, metres, box)", 30)
    vendor, purchase_date, price, warranty_until = F(Vendor, "Bought from"), D(), N(), D()
    purpose = T("Bought for")
    store_date, first_use_date = D("Entered store"), D("First used")
    status = C("In store|In use|Under repair|Broken - repairable|Beyond repair|Disposed")
    retire_reason = C("Outdated model|Repair cost near new price|Physical damage|Other", "Why beyond repair")
    retire_reason.blank = True
    retire_notes = X("Beyond repair: decision and rationale")
    branch, location, holder = F(Branch), T("Exact location"), F(Person, "Current user")
    operating_system, software = T(), X("Standard software installed")
    specs = m.JSONField("Category specifications", default=dict, blank=True)
    image = FILE("Image")
    access_method = T("Access type (NFC, PIN, fingerprint)")
    def __str__(self): return f"{self.tag} {self.category}"
class Device(m.Model):
    name = T("Device name", req=True)
    category = C("ISP|Router|Firewall|Switch|Server|Access point|Rack|NVR|DVR|CCTV camera|Door access|Fingerprint device|Other")
    brand, model, serial = T(), T(), T()
    specs = m.JSONField("Category specifications", default=dict, blank=True)
    image = FILE("Image")
    branch, location = F(Branch), T("Exact location")
    ip_address = m.GenericIPAddressField("IP address", null=True, blank=True)
    online = m.BooleanField("Active on network", default=False)
    condition = C("Working|Broken - repairable|Beyond repair")
    broken_reason = X("Fault / why beyond repair")
    installed_on = D("Installed on")
    connected_to = F("self", "Connected to (uplink)")
    backup_link = F("self", "Backup link")
    inventory_item = F(Item, "Inventory record")
    pos_x = m.IntegerField(null=True, blank=True, editable=False)
    pos_y = m.IntegerField(null=True, blank=True, editable=False)
    removed = m.BooleanField("Removed from map", default=False, editable=False)
    def __str__(self): return self.name

class Port(m.Model):
    device = m.ForeignKey(Device, m.CASCADE)
    number = m.CharField("Port", max_length=40)
    status = m.CharField(max_length=10, choices=[(v, v) for v in ("Up","Down","Disabled")], default="Down")
    vlan, speed = T("VLAN", 30), T(n=30)
    mac = T("MAC address", 40)
    ip = m.GenericIPAddressField("IP address", null=True, blank=True)
    connected = F(Device, "Connected device")
    description = T("What is plugged in")
    class Meta:
        constraints = [m.UniqueConstraint(fields=["device", "number"], name="one_port_per_device")]
    def __str__(self): return f"{self.device} {self.number}"

class Movement(m.Model):
    item = F(Item, req=True)
    kind = C("Stock out|Transfer|Return to store")
    from_person, from_branch = F(Person, "From user"), F(Branch, "From branch")
    to_person, to_branch = F(Person, "To user"), F(Branch, "To branch")
    when = m.DateTimeField("Date and time")
    reason, authorized_by = T(req=True), T(req=True)
    handed_over_by = T(req=True)
    form = FILE("Signed authorization form")
class Repair(m.Model):
    item, branch = F(Item, req=True), F(Branch, "Requesting branch", True)
    error = m.TextField("Error / fault")
    facility = F(Vendor, "Repair facility")
    estimated_cost, actual_cost = N(), N()
    approved_by = T()
    sent_at, transport, vehicle, eta = DT("Dispatched"), T("Transport method"), T("Vehicle details"), DT("Estimated arrival")
    photo = FILE("Photo at dispatch")
    recipient = F("auth.User", "Designated recipient")
    received_at, returned_at = DT("Receipt confirmed"), DT("Returned")
    received_by = F("auth.User", "Received by")
    status = C("Requested|Sent|Received|In repair|Fixed|Not repairable")
    root_cause, fix = X(), X("How it was fixed")
    fixed_by = T()
class Software(m.Model):
    name, version = T(req=True), T()
    standard = m.BooleanField("Standard software", default=False)
    developed_by = C("Local developer|Third party")
    vendor, developer_contact, licence_expires, notes = F(Vendor), T(), D(), X()
class Database(m.Model):
    name, engine = T(req=True), T()
    server = F(Item)
    managed_by = T(req=True)
    who_has_access = X("Who has access, and what level (no passwords)")
class Incident(m.Model):
    title, item, occurred_at = T(req=True), F(Item), DT("Happened at")
    circumstances, root_cause, fix = X(), X(), X("How it was fixed")
    fixed_by = T()
    reported_by, branch = F(Person, "Reported by"), F(Branch)
    priority = m.CharField(max_length=20, choices=[(v, v) for v in ("Low","Medium","High","Critical")], default="Medium")
    status = m.CharField(max_length=20, choices=[(v, v) for v in ("Open","In progress","Resolved")], default="Open")
    screenshot = FILE("Error screenshot")
class Stock(m.Model):
    name = T("Stock item", req=True)
    unit, location = T("Unit (pcs, box, metres)", 30, True), T("Store location")
    minimum = m.PositiveIntegerField("Minimum level", default=0)
    def __str__(self): return self.name
    def balance(self):
        total = lambda k: self.stocktxn_set.filter(kind=k).aggregate(n=m.Sum("quantity"))["n"] or 0
        return total("In") - total("Out")
class StockTxn(m.Model):
    stock = m.ForeignKey(Stock, m.PROTECT, verbose_name="Stock item")
    kind = C("In|Out", "In or out")
    quantity = m.PositiveIntegerField()
    date = m.DateField()
    person, branch = F(Person, "Issued to"), F(Branch)
    reason, authorized_by = T("Reason / invoice", req=True), T(req=True)
class Document(m.Model):
    title, category, location = T(req=True), T(), T("Physical file or link")
    file, notes = FILE("Scanned copy"), X("Notes (no passwords)")
class History(m.Model):
    when = m.DateTimeField(auto_now_add=True)
    user, action, record = T(), T(), T(n=200)
    changes = X("Before and after")
class Profile(m.Model):
    user = m.OneToOneField("auth.User", m.CASCADE)
    branch = F(Branch, "Limit to branch")
    totp_secret = m.CharField(max_length=40, blank=True, editable=False)
class PurchaseRequest(m.Model):
    title, category = T("What to buy", req=True), T()
    quantity = m.PositiveIntegerField(default=1)
    estimated_cost, vendor, branch = N("Estimated total cost"), F(Vendor), F(Branch, req=True)
    justification = m.TextField()
    quotation = FILE("Quotation")
    status = m.CharField(max_length=20, default="Pending", choices=[(v, v) for v in ("Pending","Approved","Rejected","Received")])
    requested_by, decided_by = F("auth.User", "Requested by"), F("auth.User", "Decided by")
    decided_at, decision_note = DT("Decided at"), T("Decision note", 300)
