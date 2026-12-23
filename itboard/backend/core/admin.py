from django.contrib import admin
from .api import MODELS
from .models import Profile
admin.site.register(Profile)
admin.site.register(list(MODELS.values()))
