from decimal import Decimal
import hashlib

from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Case, CharField, F, Q, Value, When
from django.utils import timezone

from app.models import Devolucion, Ejemplar, Prestamo, Reserva, Usuario, ValidacionFacial
from app.reconocimiento_facial.almacenamiento_fotos import leer_rostro
from app.reconocimiento_facial.comparacion_rostros import comparar_fotografias
from app.reconocimiento_facial.validacion_captura import validar_captura
from app.seguridad import exigir_bibliotecario
from app.services.inventario import movimiento


# Recojo con reconocimiento facial y prestamos

SALT_RECOJO = 'biblioteca.recojo.verificado'
SEGUNDOS_VERIFICACION_RECOJO = 120


def validar_recojo(
    pk, operador, fecha_vencimiento, observacion,
    foto, captura_token, consentimiento, sesion_operador
):
    """Verificar identidad sin registrar todavía la entrega del libro."""

    exigir_bibliotecario(operador)

    if not sesion_operador:
        raise ValidationError('Vuelve a iniciar sesión antes de verificar la identidad.')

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

        huella = hashlib.sha256(registrada).hexdigest()
        if not resultado.get('verified'):
            # Conservar el registro de los intentos sin coincidencia.
            return atender_reserva(
                pk, operador, fecha_vencimiento, observacion, resultado, huella,
                usuario_verificado=reserva.id_usuario_id,
            )
        return signing.dumps({
            'reserva': pk,
            'operador': operador.pk,
            'usuario': reserva.id_usuario_id,
            'sesion': sesion_operador,
            'auth': operador.get_session_auth_hash(),
            'fecha_vencimiento': fecha_vencimiento.isoformat(),
            'observacion': observacion or '',
            'huella': huella,
            'resultado': {
                'verified': True,
                'distance': float(resultado['distance']),
                'threshold': float(resultado['threshold']),
                'model': resultado.get('model', 'Facenet512'),
            },
        }, salt=SALT_RECOJO)

    finally:
        cache.delete(llave)


def confirmar_recojo_verificado(
    pk, operador, fecha_vencimiento, observacion, certificado, sesion_operador,
):
    """Aceptar únicamente una prueba de identidad emitida por el servidor."""
    exigir_bibliotecario(operador)
    try:
        if not isinstance(certificado, str) or not certificado or len(certificado) > 4096:
            raise ValueError
        datos = signing.loads(
            certificado, salt=SALT_RECOJO, max_age=SEGUNDOS_VERIFICACION_RECOJO,
        )
        if (
            not sesion_operador
            or datos['reserva'] != pk
            or datos['operador'] != operador.pk
            or datos['sesion'] != sesion_operador
            or datos['auth'] != operador.get_session_auth_hash()
            or datos['fecha_vencimiento'] != fecha_vencimiento.isoformat()
            or datos['observacion'] != (observacion or '')
            or datos['resultado']['verified'] is not True
        ):
            raise ValueError
        resultado, huella, usuario_verificado = datos['resultado'], datos['huella'], datos['usuario']
    except (signing.BadSignature, KeyError, TypeError, ValueError) as exc:
        raise ValidationError(
            'Verifica nuevamente la identidad. La prueba falta, venció o los datos cambiaron.'
        ) from exc

    from app.services.reservas import sincronizar_reservas_vencidas

    sincronizar_reservas_vencidas(operador)
    sincronizar_prestamos_vencidos(operador)
    return atender_reserva(
        pk, operador, fecha_vencimiento, observacion, resultado, huella,
        usuario_verificado=usuario_verificado,
    )


@transaction.atomic
def atender_reserva(
    pk, operador, fecha_vencimiento,
    observacion, resultado, huella_foto, usuario_verificado=None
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

    if usuario_verificado is not None and estudiante.pk != usuario_verificado:
        raise ValidationError('El estudiante de la reserva cambió. Repite la verificación.')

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


# Devoluciones

@transaction.atomic
def registrar_devolucion(pk, condicion_libro, observacion, operador):
    exigir_bibliotecario(operador)
    if condicion_libro not in dict(Devolucion.CONDICIONES):
        raise ValidationError('Condición de libro inválida.')
    ejemplar_id = Prestamo.objects.values_list('id_reserva__id_ejemplar_id', flat=True).get(pk=pk)
    ejemplar = Ejemplar.objects.select_for_update().get(pk=ejemplar_id)
    prestamo = Prestamo.objects.select_for_update().get(pk=pk)
    if prestamo.estado == 'DEVUELTO' or Devolucion.objects.filter(id_prestamo=prestamo).exists():
        raise ValidationError('Este préstamo ya fue devuelto.')
    if ejemplar.estado != 'PRESTADO':
        raise ValidationError('El estado del ejemplar no corresponde a un préstamo activo.')
    otra_reserva = Reserva.objects.filter(id_ejemplar=ejemplar,
        estado='PENDIENTE').exclude(pk=prestamo.id_reserva_id).exists()
    if otra_reserva:
        raise ValidationError('Hay otra reserva inconsistente. Revísala antes de devolver.')
    devolucion = Devolucion.objects.create(id_prestamo=prestamo, id_bibliotecario=operador,
        condicion_libro=condicion_libro, observacion=observacion or None)
    prestamo.estado = 'DEVUELTO'
    prestamo.save(update_fields=['estado'])
    anterior = ejemplar.estado
    ejemplar.estado = 'NO_DISPONIBLE' if condicion_libro == 'DANADO' else 'DISPONIBLE'
    ejemplar.save(update_fields=['estado'])
    movimiento(ejemplar, operador, anterior, 'DEVOLUCION', observacion)
    return devolucion


def sincronizar_prestamos_vencidos(operador):
    """Actualizar vencimientos propios o globales según el rol autorizado."""
    consulta = Prestamo.objects.filter(
        estado='ACTIVO', fecha_vencimiento__lte=timezone.now()
    )
    if isinstance(operador, Usuario) and operador.rol == 'ESTUDIANTE':
        from app.services.usuarios import exigir_estudiante

        exigir_estudiante(operador)
        consulta = consulta.filter(id_reserva__id_usuario=operador)
    else:
        exigir_bibliotecario(operador)
    return consulta.update(estado='VENCIDO')


# Consultas de consultar_prestamos

def consultar_prestamos(filtros):
    consulta = Prestamo.objects.select_related('id_reserva__id_usuario',
        'id_reserva__id_ejemplar__id_libro').defer(
        'id_reserva__id_usuario__password', 'id_reserva__id_usuario__foto_registro',
        'id_reserva__id_ejemplar__id_libro__imagen_portada')
    consulta = consulta.annotate(estado_actual=Case(When(estado='ACTIVO', fecha_vencimiento__lte=timezone.now(),
        then=Value('VENCIDO')), default=F('estado'), output_field=CharField()))
    if filtros.get('q'):
        busqueda = filtros['q']
        consulta = consulta.filter(Q(id_reserva__id_usuario__codigo_estudiante__icontains=busqueda)
            | Q(id_reserva__id_usuario__nombres__icontains=busqueda) | Q(id_reserva__id_usuario__apellidos__icontains=busqueda)
            | Q(id_reserva__id_ejemplar__id_libro__titulo__icontains=busqueda))
    if filtros.get('estado') in dict(Prestamo.ESTADOS):
        consulta = consulta.filter(estado_actual=filtros['estado'])
    return consulta.order_by('-fecha_prestamo', '-pk')
