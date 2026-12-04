import ipaddress
import secrets
from urllib.parse import urlsplit
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from app.models import Usuario

SALT = 'biblioteca.desarrollo.local'


def obtener_operador_desarrollo():
    """Operador técnico exclusivo de las entradas explícitas de desarrollo."""
    if not settings.DEBUG:
        raise PermissionDenied
    operador, creado = Usuario.objects.get_or_create(
        correo='operador.desarrollo@biblioteca.local', defaults={
            'nombres': 'Operador', 'apellidos': 'Desarrollo local',
            'rol': 'BIBLIOTECARIO', 'estado': 'ACTIVO', 'password': make_password(None),
        })
    if operador.rol != 'BIBLIOTECARIO' or not operador.is_active:
        raise PermissionDenied('El operador de desarrollo debe ser bibliotecario y estar activo.')
    return operador, creado


def es_local(request):
    try:
        local = ipaddress.ip_address(request.META.get('REMOTE_ADDR', '')).is_loopback
    except ValueError:
        return False
    return (settings.DEBUG and local and not request.META.get('HTTP_X_FORWARDED_FOR')
            and urlsplit('//'+request.get_host()).hostname in ('localhost', '127.0.0.1', '::1'))


def emitir_acceso(operador):
    if not settings.DEBUG or operador.rol != 'BIBLIOTECARIO' or not operador.is_active:
        raise PermissionDenied
    nonce = secrets.token_urlsafe(32)
    sesion = SessionStore()
    sesion['operador_desarrollo'] = operador.pk
    sesion['nonce'] = nonce
    sesion.set_expiry(300)
    sesion.create()
    return signing.dumps({'sesion': sesion.session_key, 'nonce': nonce}, salt=SALT)


def comprobar_acceso(token, consumir=False):
    try:
        datos = signing.loads(token, salt=SALT, max_age=300)
        with transaction.atomic():
            qs = Session.objects.select_for_update() if consumir else Session.objects
            sesion = qs.get(session_key=datos['sesion'], expire_date__gt=timezone.now())
            contenido = sesion.get_decoded()
            if not constant_time_compare(contenido.get('nonce', ''), datos['nonce']):
                raise ValidationError('Acceso inválido.')
            operador = Usuario.objects.get(pk=contenido['operador_desarrollo'], rol='BIBLIOTECARIO', estado='ACTIVO')
            if consumir:
                sesion.delete()
            return operador
    except (signing.BadSignature, Session.DoesNotExist, Usuario.DoesNotExist, KeyError, TypeError, ValidationError) as exc:
        raise ValidationError('El acceso venció o ya se utilizó. Genera otro desde la terminal.') from exc
