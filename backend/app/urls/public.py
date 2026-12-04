from django.urls import path
from app.views.inicio_view import inicio
from app.views.usuario_view import login_view, logout_view, registro_view
from app.views.facial_view import validar_fotograma

urlpatterns = [
    path("", inicio, name="inicio"),
    path("login/", login_view, name="login"),
    path("registro/", registro_view, name="registro"),
    path("registro/validar-rostro/", validar_fotograma, name="validar_rostro"),
    path("logout/", logout_view, name="logout"),
]
