"""Rutas principales: delega las rutas a cada área funcional."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("app.urls.public")),
    path("", include("app.urls.estudiante")),
    path("", include("app.urls.bibliotecario")),
]
