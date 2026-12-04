"""Autenticación de la tabla legada sin sustituir auth.User ni su admin."""

from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.hashers import check_password, make_password

from app.models import Usuario


class UsuarioBackend(BaseBackend):
    def authenticate(self, request, correo=None, password=None):
        # 'correo' separa explícitamente este acceso del username del admin.
        if correo is None or password is None:
            return None
        try:
            usuario = Usuario.objects.get(correo__iexact=correo.strip())
        except Usuario.DoesNotExist:
            # Ejecutar también el hasher para correos inexistentes.
            make_password(password)
            return None
        valido = check_password(password, usuario.password)
        if valido and usuario.is_active:
            return usuario
        return None

    def get_user(self, user_id):
        try:
            return Usuario.objects.get(pk=user_id, estado='ACTIVO')
        except Usuario.DoesNotExist:
            return None
