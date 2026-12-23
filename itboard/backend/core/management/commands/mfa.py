import pyotp, qrcode
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from core.models import Profile
class Command(BaseCommand):
    def add_arguments(self, p): p.add_argument("username")
    def handle(self, *a, username, **k):
        user = User.objects.get(username=username)
        p, _ = Profile.objects.get_or_create(user=user)
        p.totp_secret = pyotp.random_base32()
        p.save()
        code = qrcode.QRCode()
        code.add_data(pyotp.TOTP(p.totp_secret).provisioning_uri(username, issuer_name="IT Board"))
        code.print_ascii(invert=True)
        self.stdout.write("Scan with an authenticator app. Key: " + p.totp_secret)
