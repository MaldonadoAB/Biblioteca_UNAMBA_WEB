
import hashlib
from decimal import Decimal

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from app.models import Ejemplar, Prestamo, Reserva, Usuario, ValidacionFacial
from app.services.inventario_service import exigir_bibliotecario, movimiento
from app.services.facial_service import validar_captura
from app.reconocimiento_facial.verificacion import comparar_fotografias
from app.reconocimiento_facial.almacenamiento import leer_rostro


def validar_recojo(
    pk, operador, fecha_vencimiento, observacion,
    foto, captura_token, consentimiento
):
    """La inferencia ocurre antes de bloquear el inventario."""

    exigir_bibliotecario(operador)

    reserva = Reserva.objects.select_related(
        'id_usuario'
    ).get(pk=pk)

    if (
        reserva.estado != 'PENDIENTE'
        or reserva.fecha_limite_recojo <= timezone.now()
    ):
        raise ValidationError(
            'Esta reserva ya no puede atenderse.'
        )

    if (
        not reserva.id_usuario.is_active
        or not reserva.id_usuario.foto_registro
    ):
        raise ValidationError(
            'El estudiante está inactivo o no tiene fotografía registrada.'
        )

    llave = f'recojo:{operador.pk}'

    if not cache.add(llave, True, 60):
        raise ValidationError(
            'Hay otra validación en curso.',
            code='en_curso'
        )

    try:
        registrada = leer_rostro(
            reserva.id_usuario.foto_registro
        )

        actual = validar_captura(
            foto,
            captura_token,
            consentimiento
        )

        resultado = comparar_fotografias(
            registrada,
            actual
        )

        return atender_reserva(
            pk,
            operador,
            fecha_vencimiento,
            observacion,
            resultado,
            hashlib.sha256(registrada).hexdigest()
        )

    finally:
        cache.delete(llave)


@transaction.atomic
def atender_reserva(
    pk, operador, fecha_vencimiento,
    observacion, resultado, huella_foto
):
    """Revisar y bloquear nuevamente despues de comparar."""

    exigir_bibliotecario(operador)

    ejemplar_id = Reserva.objects.values_list(
        'id_ejemplar_id',
        flat=True
    ).get(pk=pk)

    ejemplar = Ejemplar.objects.select_for_update().get(
        pk=ejemplar_id
    )

    reserva = Reserva.objects.select_for_update().get(pk=pk)

    estudiante = Usuario.objects.select_for_update().get(
        pk=reserva.id_usuario_id
    )

    if (
        reserva.estado != 'PENDIENTE'
        or reserva.fecha_limite_recojo <= timezone.now()
    ):
        raise ValidationError(
            'La reserva no es válida o su plazo de recojo venció.'
        )

    if (
        ejemplar.estado != 'RESERVADO'
        or Prestamo.objects.filter(
            id_reserva=reserva
        ).exists()
    ):
        raise ValidationError(
            'Este ejemplar ya no está reservado para esta operación.'
        )

    if (
        not estudiante.is_active
        or estudiante.rol != 'ESTUDIANTE'
        or not estudiante.foto_registro
    ):
        raise ValidationError(
            'El estudiante está inactivo o no tiene fotografía registrada.'
        )

    registrada = leer_rostro(estudiante.foto_registro)

    if hashlib.sha256(registrada).hexdigest() != huella_foto:
        raise ValidationError(
            'La fotografía del estudiante cambió. Repite la validación.'
        )

    if fecha_vencimiento <= timezone.now():
        raise ValidationError(
            'El vencimiento debe estar en el futuro.'
        )

    coincide = bool(resultado.get('verified'))

    ValidacionFacial.objects.create(
        id_usuario=estudiante,
        id_bibliotecario=operador,
        id_reserva=reserva,
        tipo='RECOJO',
        resultado='COINCIDE' if coincide else 'NO_COINCIDE',
        distancia=Decimal(str(resultado['distance'])),
        umbral=Decimal(str(resultado['threshold'])),
        modelo=resultado.get('model', 'Facenet512'),
    )

    if not coincide:
        return None

    prestamo = Prestamo.objects.create(
        id_reserva=reserva,
        id_bibliotecario=operador,
        fecha_vencimiento=fecha_vencimiento,
        observacion=observacion or None,
        estado='ACTIVO'
    )

    reserva.estado = 'ATENDIDA'
    reserva.save(update_fields=['estado'])

    anterior = ejemplar.estado
    ejemplar.estado = 'PRESTADO'
    ejemplar.save(update_fields=['estado'])

    movimiento(
        ejemplar,
        operador,
        anterior,
        'PRESTAMO',
        'Préstamo desde reserva validada'
    )

    return prestamo
