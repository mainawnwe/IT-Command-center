import pyotp
from django.conf import settings
from django.contrib.auth import authenticate, login
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme as safe
from .models import Profile

def sign_in(request):
    error, p = "", request.POST
    if request.method == "POST":
        key = "fail:" + p.get("username", "").lower()
        if cache.get(key, 0) >= 5:
            error = "Too many attempts. Try again in 15 minutes."
        else:
            user = authenticate(request, username=p.get("username"), password=p.get("password"))
            secret = user and Profile.objects.filter(user=user).values_list("totp_secret", flat=True).first()
            code_ok = pyotp.TOTP(secret).verify(p.get("code", ""), valid_window=1) if secret else not settings.MFA_REQUIRED
            if user and code_ok:
                cache.delete(key)
                login(request, user)
                url = request.GET.get("next", "/")
                return redirect(url if safe(url, {request.get_host()}) else "/")
            cache.set(key, cache.get(key, 0) + 1, 900)
            error = "Sign-in failed."
    return render(request, "login.html", {"error": error})
