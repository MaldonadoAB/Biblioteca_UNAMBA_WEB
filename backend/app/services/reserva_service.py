
import hashlib
import secrets
from datetime import timedelta
from decimal import Decimal

from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from app.models import Ejemplar, Libro, Prestamo, Reserva, Usuario, ValidacionFacial
from app.services.inventario_service import exigir_bibliotecario, movimiento
from app.services.estudiante_service import exigir_estudiante
from app.services.facial_service import validar_captura
from app.reconocimiento_facial.verificacion import comparar_fotografias
from app.reconocimiento_facial.almacenamiento import leer_rostro


MAX_RESERVAS = 3
MAX_PRESTAMOS = 3
PLAZO_RECOJO = timedelta(hours=24)
SALT_RESERVA = 'estudiante.reserva.confirmacion'


def validar_restricciones(usuario, libro_id):
    exigir_estudiante(usuario)

    if Prestamo.objects.filter(
        id_reserva__id_usuario=usuario
    ).exclude(estado='DEVUELTO').filter(
        fecha_vencimiento__lte=timezone.now()
    ).exists():
        raise ValidationError(
            'Tienes un préstamo vencido. Devuélvelo antes de reservar.'
        )

    pendientes = Reserva.objects.filter(
        id_usuario=usuario,
        estado='PENDIENTE',
        fecha_limite_recojo__gt=timezone.now()
    )

    activos = Prestamo.objects.filter(
        id_reserva__id_usuario=usuario
    ).exclude(estado='DEVUELTO')

    if pendientes.filter(
        id_ejemplar__id_libro_id=libro_id
    ).exists() or activos.filter(
        id_reserva__id_ejemplar__id_libro_id=libro_id
    ).exists():
        raise ValidationError(
            'Ya tienes una reserva o préstamo de este libro.'
        )

    if pendientes.count() >= MAX_RESERVAS:
        raise ValidationError(
            'Puedes tener hasta 3 reservas pendientes.'
        )

    if activos.count() >= MAX_PRESTAMOS:
        raise ValidationError(
            'Ya tienes 3 préstamos activos. Devuelve uno antes de reservar.'
        )


def verificar_reserva_estudiante(
    usuario, libro_id, foto, captura_token,
    consentimiento, sesion_usuario
):
    """Validar identidad antes de reservar."""

    exigir_estudiante(usuario)

    actual = Usuario.objects.get(
        pk=usuario.pk,
        rol='ESTUDIANTE',
        estado='ACTIVO'
    )

    validar_restricciones(actual, libro_id)

    if not actual.foto_registro:
        raise ValidationError(
            'Tu cuenta no tiene una fotografía registrada. '
            'Contacta a la biblioteca.'
        )

    if not Libro.objects.filter(
        pk=libro_id, estado=True
    ).exists():
        raise ValidationError(
            'Este libro ya no está disponible en el catálogo.'
        )

    if not Ejemplar.objects.filter(
        id_libro_id=libro_id,
        estado='DISPONIBLE'
    ).exists():
        raise ValidationError(
            'No quedan ejemplares disponibles. Prueba con otro libro.'
        )

    llave = f'reserva-facial:{actual.pk}'

    if not cache.add(llave, True, 60):
        raise ValidationError(
            'Hay una verificación en curso. Espera un momento.',
            code='en_curso'
        )

    try:
        registrada = leer_rostro(actual.foto_registro)

        nueva = validar_captura(
            foto,
            captura_token,
            consentimiento,
            exigir_vitalidad=True
        )

        resultado = comparar_fotografias(
            registrada,
            nueva
        )

        if not resultado.get('verified'):
            raise ValidationError(
                'El rostro no coincide con tu registro. Repite la captura.'
            )

        nonce = secrets.token_urlsafe(32)

        prueba = SessionStore()

        prueba['reserva_verificada'] = {
            'usuario': actual.pk,
            'libro': libro_id,
            'nonce': nonce,
            'sesion_usuario': sesion_usuario,
            'auth': actual.get_session_auth_hash(),
            'huella': hashlib.sha256(registrada).hexdigest(),
            'distancia': float(resultado['distance']),
            'umbral': float(resultado['threshold']),
            'modelo': resultado.get('model', 'Facenet512'),
        }

        prueba.set_expiry(120)
        prueba.create()

        return signing.dumps(
            {
                'sesion': prueba.session_key,
                'nonce': nonce
            },
            salt=SALT_RESERVA
        )

    finally:
        cache.delete(llave)


@transaction.atomic
def confirmar_reserva_estudiante(
    usuario, libro_id, certificado, sesion_usuario
):
    exigir_estudiante(usuario)

    try:
        datos = signing.loads(
            certificado,
            salt=SALT_RESERVA,
            max_age=120
        )

        copia = Ejemplar.objects.select_for_update(
            skip_locked=True
        ).select_related('id_libro').filter(
            id_libro_id=libro_id,
            estado='DISPONIBLE',
            id_libro__estado=True
        ).order_by('pk').first()

        if copia is None:
            raise ValidationError(
                'No hay ejemplares libres en este momento. '
                'Vuelve al catálogo.'
            )

        actual = Usuario.objects.select_for_update().get(
            pk=usuario.pk,
            rol='ESTUDIANTE',
            estado='ACTIVO'
        )

        prueba = Session.objects.select_for_update().get(
            session_key=datos['sesion'],
            expire_date__gt=timezone.now()
        )

        evidencia = prueba.get_decoded()['reserva_verificada']

        registrada = leer_rostro(actual.foto_registro)
        huella_actual = hashlib.sha256(registrada).hexdigest()

        if (
            evidencia['nonce'] != datos['nonce']
            or evidencia['usuario'] != actual.pk
            or evidencia['libro'] != libro_id
            or evidencia['sesion_usuario'] != sesion_usuario
            or evidencia['auth'] != actual.get_session_auth_hash()
            or evidencia['huella'] != huella_actual
        ):
            raise ValidationError(
                'Repite la verificación de tu identidad.'
            )

        validar_restricciones(actual, libro_id)

        if (
            Reserva.objects.filter(
                id_ejemplar=copia,
                estado='PENDIENTE'
            ).exists()
            or Prestamo.objects.filter(
                id_reserva__id_ejemplar=copia
            ).exclude(estado='DEVUELTO').exists()
        ):
            raise ValidationError(
                'El ejemplar tiene otra operación activa. '
                'Inténtalo nuevamente.'
            )

        reserva = Reserva.objects.create(
            id_usuario=actual,
            id_ejemplar=copia,
            estado='PENDIENTE',
            fecha_limite_recojo=timezone.now() + PLAZO_RECOJO
        )

        ValidacionFacial.objects.create(
            id_usuario=actual,
            id_reserva=reserva,
            tipo='RESERVA',
            resultado='COINCIDE',
            distancia=Decimal(str(evidencia['distancia'])),
            umbral=Decimal(str(evidencia['umbral'])),
            modelo=evidencia['modelo']
        )

        copia.estado = 'RESERVADO'
        copia.save(update_fields=['estado'])

        movimiento(
            copia,
            actual,
            'DISPONIBLE',
            'RESERVA',
            'Reserva del estudiante con identidad verificada'
        )

        prueba.delete()

        return reserva

    except (
        signing.BadSignature,
        Session.DoesNotExist,
        KeyError,
        TypeError,
        ValueError
    ) as exc:
        raise ValidationError(
            'La verificación venció o ya se utilizó. Repite la captura.'
        ) from exc

    except Usuario.DoesNotExist as exc:
        raise ValidationError(
            'Tu cuenta ya no está activa.'
        ) from exc


@transaction.atomic
def registrar_reserva(
    estudiante, ejemplar, fecha_limite_recojo,
    observacion, operador
):
    exigir_bibliotecario(operador)

    copia = Ejemplar.objects.select_for_update().select_related(
        'id_libro'
    ).get(pk=ejemplar.pk)

    alumno = Usuario.objects.select_for_update().get(
        pk=estudiante.pk,
        rol='ESTUDIANTE'
    )

    if (
        not alumno.is_active
        or copia.estado != 'DISPONIBLE'
        or not copia.id_libro.estado
    ):
        raise ValidationError(
            'El estudiante o el ejemplar ya no están disponibles.'
        )

    if fecha_limite_recojo <= timezone.now():
        raise ValidationError(
            'El plazo de recojo debe estar en el futuro.'
        )

    if (
        Reserva.objects.filter(
            id_ejemplar=copia,
            estado='PENDIENTE'
        ).exists()
        or Prestamo.objects.filter(
            id_reserva__id_ejemplar=copia
        ).exclude(estado='DEVUELTO').exists()
    ):
        raise ValidationError(
            'El ejemplar tiene una operación activa.'
        )

    reserva = Reserva.objects.create(
        id_usuario=alumno,
        id_ejemplar=copia,
        estado='PENDIENTE',
        fecha_limite_recojo=fecha_limite_recojo,
        observacion=observacion or None
    )

    copia.estado = 'RESERVADO'
    copia.save(update_fields=['estado'])

    movimiento(
        copia,
        operador,
        'DISPONIBLE',
        'RESERVA',
        'Reserva registrada en atención bibliotecaria'
    )

    return reserva


@transaction.atomic
def cerrar_reserva(pk, operador, vencida=False):
    estudiante = (
        isinstance(operador, Usuario)
        and operador.rol == 'ESTUDIANTE'
    )

    if estudiante:
        exigir_estudiante(operador)
    else:
        exigir_bibliotecario(operador)

    ejemplar_id = Reserva.objects.values_list(
        'id_ejemplar_id', flat=True
    ).get(pk=pk)

    ejemplar = Ejemplar.objects.select_for_update().get(
        pk=ejemplar_id
    )

    reserva = Reserva.objects.select_for_update().get(pk=pk)

    if estudiante:

        if reserva.id_usuario_id != operador.pk:
            raise PermissionDenied(
                'Solo puedes modificar tus reservas.'
            )

        try:
            Usuario.objects.select_for_update().get(
                pk=operador.pk,
                rol='ESTUDIANTE',
                estado='ACTIVO'
            )

        except Usuario.DoesNotExist as exc:
            raise PermissionDenied(
                'Tu cuenta ya no está activa.'
            ) from exc

    if reserva.estado not in ('PENDIENTE', 'BORRADOR'):
        raise ValidationError(
            'La reserva ya no está pendiente.'
        )

    if Prestamo.objects.filter(id_reserva=reserva).exists():
        raise ValidationError(
            'La reserva ya tiene un préstamo. Registra su devolución.'
        )

    if vencida and reserva.fecha_limite_recojo > timezone.now():
        raise ValidationError(
            'La reserva todavía no ha vencido.'
        )

    vencida = (
        vencida
        or reserva.fecha_limite_recojo <= timezone.now()
    )

    reserva.estado = 'VENCIDA' if vencida else 'CANCELADA'
    reserva.save(update_fields=['estado'])

    otras = Reserva.objects.filter(
        id_ejemplar=ejemplar,
        estado='PENDIENTE'
    ).exclude(pk=pk).exists()

    prestado = Prestamo.objects.filter(
        id_reserva__id_ejemplar=ejemplar
    ).exclude(estado='DEVUELTO').exists()

    if ejemplar.estado == 'RESERVADO' and not otras and not prestado:

        anterior = ejemplar.estado
        ejemplar.estado = 'DISPONIBLE'
        ejemplar.save(update_fields=['estado'])

        movimiento(
            ejemplar,
            operador,
            anterior,
            'VENCIMIENTO_RESERVA' if vencida else 'CANCELACION'
        )

    return reserva
