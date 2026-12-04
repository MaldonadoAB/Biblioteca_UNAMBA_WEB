import re

from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils.translation import override

from app.models import EscuelaProfesional, Usuario
from app.services.facial_service import validar_captura
from app.reconocimiento_facial.almacenamiento import (
    guardar_rostro,
    eliminar_rostro,
)

def validar_datos_estudiante(*, codigo_estudiante, nombres, apellidos, correo,
                            escuela, password, password_confirmacion):
    """Validar también aquí para impedir saltarse las reglas fuera de la vista."""
    codigo = str(codigo_estudiante).strip()
    nombres, apellidos = nombres.strip(), apellidos.strip()
    correo = correo.strip().lower()
    errores = []
    if not re.fullmatch(r'[0-9]{6}', codigo):
        errores.append('El código de estudiante debe tener exactamente seis dígitos.')
    if not nombres or not apellidos or len(nombres) > 100 or len(apellidos) > 100:
        errores.append('Nombres y apellidos son obligatorios y admiten hasta 100 caracteres.')
    try:
        validate_email(correo)
    except ValidationError:
        errores.append('Ingresa un correo válido.')
    if correo != f'{codigo}@unamba.edu.pe' or len(correo) > 150:
        errores.append('El correo institucional debe ser tu código seguido de @unamba.edu.pe.')
    if not password or password != password_confirmacion:
        errores.append('Las contraseñas son obligatorias y deben coincidir.')
    if len(password) > 1024:
        errores.append('La contraseña es demasiado larga.')
    if errores:
        raise ValidationError(errores)

    usuario = Usuario(
        codigo_estudiante=codigo, nombres=nombres, apellidos=apellidos,
        correo=correo, rol='ESTUDIANTE', estado='ACTIVO',
    )
    # Los validadores existentes se aplican a las columnas reales del usuario.
    with override('es'):
        validate_password(password, user=usuario)
    escuela_id = getattr(escuela, 'pk', escuela)
    try:
        usuario.id_escuela = EscuelaProfesional.objects.get(pk=escuela_id, estado=True)
    except (EscuelaProfesional.DoesNotExist, ValueError, TypeError):
        errores.append('Selecciona una escuela profesional existente y activa.')
    if Usuario.objects.filter(codigo_estudiante=codigo).exists():
        errores.append('El código de estudiante ya está registrado.')
    if Usuario.objects.filter(correo__iexact=correo).exists():
        errores.append('El correo institucional ya está registrado.')
    if errores:
        raise ValidationError(errores)
    return usuario


def registrar_estudiante(*, foto_registro=None, captura_token=None,
                        consentimiento_facial=False, **datos):

    foto = validar_captura(
        foto_registro,
        captura_token,
        consentimiento_facial
    )

    ruta = None

    try:
        with transaction.atomic():
            usuario = validar_datos_estudiante(**datos)

            usuario.id_escuela = (
                EscuelaProfesional.objects
                .select_for_update().get(
                    pk=usuario.id_escuela_id,
                    estado=True
                )
            )

            usuario.password = make_password(datos['password'])

            ruta = guardar_rostro(usuario, foto)
            usuario.foto_registro = ruta

            usuario.save(force_insert=True)

    except Exception as exc:
        if ruta:
            eliminar_rostro(ruta)

        if isinstance(exc, EscuelaProfesional.DoesNotExist):
            raise ValidationError(
                'La escuela seleccionada ya no está activa.'
            ) from exc

        if isinstance(exc, IntegrityError):
            if exc.args and exc.args[0] == 1062:
                raise ValidationError(
                    'El código o correo ya está registrado.'
                ) from exc

        raise

    return usuario
