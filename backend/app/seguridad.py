from functools import wraps
from urllib.parse import urlsplit
import ipaddress

from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY
from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.views.decorators.cache import never_cache

from app.models import Usuario


# Autenticacion de usuarios

def compatibilizar_sesiones(get_response):
    """Conservar las sesiones previas al cambio de ruta del backend."""
    def procesar_sesion(request):
        if request.session.get(BACKEND_SESSION_KEY) == 'app.backends.UsuarioBackend':
            request.session[BACKEND_SESSION_KEY] = 'app.seguridad.UsuarioBackend'
        return get_response(request)
    return procesar_sesion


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


# Permisos de acceso

def usuario_required(view=None, *, rol=None):
    """Reservar vistas de negocio a Usuario; no admitir auth.User del admin."""
    def decorate(func):
        @wraps(func)
        def wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not isinstance(user, Usuario) or not user.is_active:
                raise PermissionDenied
            if rol is not None and user.rol != rol:
                raise PermissionDenied
            return func(request, *args, **kwargs)
        return wrapped
    return decorate(view) if view is not None else decorate


# Restriccion del acceso local



def es_local(request):
    try:
        local = ipaddress.ip_address(request.META.get('REMOTE_ADDR', '')).is_loopback
    except ValueError:
        return False
    return (settings.DEBUG and local and not request.META.get('HTTP_X_FORWARDED_FOR')
            and urlsplit('//'+request.get_host()).hostname in ('localhost', '127.0.0.1', '::1'))


# Acceso del bibliotecario

def bibliotecario_required(view):
    @usuario_required(rol='BIBLIOTECARIO')
    @wraps(view)
    def protegida(request, *args, **kwargs):
        if request.session.get('bibliotecario_desarrollo') and not es_local(request):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return never_cache(protegida)


def administrador_biblioteca_required(view):
    # Solo el bibliotecario autorizado y autenticado con sus credenciales.
    @bibliotecario_required
    @wraps(view)
    def protegida(request, *args, **kwargs):
        if (request.session.get('bibliotecario_desarrollo')
                or not request.user.puede_registrar_bibliotecarios):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return protegida


# Validacion del operador bibliotecario

def exigir_bibliotecario(operador):
    if not isinstance(operador, Usuario) or not operador.pk or not operador.is_active or operador.rol != 'BIBLIOTECARIO':
        raise PermissionDenied('Se requiere un bibliotecario activo.')


# Consultas de id_filtro_valido

def id_filtro_valido(valor):
    return (isinstance(valor, str) and 1 <= len(valor) <= 10 and valor.isascii()
            and valor.isdecimal() and 0 < int(valor) <= 2147483647)
