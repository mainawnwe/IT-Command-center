from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core import api
r = DefaultRouter()
for key, model in api.MODELS.items():
    r.register(key, api.make(key, model), basename=key)
from core.login import sign_in
from django.views.generic import RedirectView
urlpatterns = [path("api-auth/login/", sign_in), path("admin/login/", RedirectView.as_view(url="/api-auth/login/", query_string=True)), path("admin/", admin.site.urls), path("api-auth/", include("rest_framework.urls")),
    path("api/meta/", api.meta), path("api/export/<str:key>/", api.export), path("api/search/", api.search), path("api/file/<path:path>", api.download),
    path("api/", include(r.urls))]
