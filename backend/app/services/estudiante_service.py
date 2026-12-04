import math

from django.db import transaction
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone
from django.db.models import BooleanField, Case, F, Value, When

from app.models import Devolucion, Usuario
from app.services.inventario_service import exigir_bibliotecario
from app.services import panel_service
from app.services.facial_service import validar_captura
from app.reconocimiento_facial.almacenamiento import (
    guardar_rostro,
    reemplazar_rostro,
)


def exigir_estudiante(usuario):
    if not isinstance(usuario, Usuario) or not usuario.pk or not usuario.is_active or usuario.rol != 'ESTUDIANTE':
        raise PermissionDenied('Se requiere una cuenta de estudiante activa.')


def mis_reservas(usuario, filtros=None):
    exigir_estudiante(usuario)
    return panel_service.reservas(filtros or {}).filter(id_usuario=usuario).annotate(
        tiene_portada=Case(When(id_ejemplar__id_libro__imagen_portada__isnull=False, then=Value(True)),
            default=Value(False), output_field=BooleanField()))


def mis_prestamos(usuario, filtros=None):
    exigir_estudiante(usuario)
    return panel_service.prestamos(filtros or {}).filter(id_reserva__id_usuario=usuario).annotate(
        tiene_portada=Case(When(id_reserva__id_ejemplar__id_libro__imagen_portada__isnull=False, then=Value(True)),
            default=Value(False), output_field=BooleanField()))


def mis_devoluciones(usuario):
    exigir_estudiante(usuario)
    return Devolucion.objects.filter(id_prestamo__id_reserva__id_usuario=usuario).select_related(
        'id_prestamo__id_reserva__id_ejemplar__id_libro').defer(
            'id_prestamo__id_reserva__id_ejemplar__id_libro__imagen_portada').order_by('-fecha_devolucion', '-pk')


def indicar_plazos(prestamos):
    ahora = timezone.now()
    for prestamo in prestamos:
        prestamo.dias_restantes = math.ceil(
            (prestamo.fecha_vencimiento - ahora).total_seconds() / 86400
        )
    return prestamos


def avisos_estudiante(usuario):
    reservas = mis_reservas(usuario).filter(estado_actual='PENDIENTE').order_by('fecha_limite_recojo')[:3]
    prestamos = mis_prestamos(usuario).exclude(estado='DEVUELTO').order_by('fecha_vencimiento')[:6]
    avisos = []

    for reserva in reservas:
        avisos.append({
            'tipo': 'recojo',
            'texto': 'Tienes un libro pendiente de recojo.',
            'libro': reserva.id_ejemplar.id_libro.titulo,
            'fecha': reserva.fecha_limite_recojo,
            'reserva': reserva.pk
        })

    for prestamo in indicar_plazos(prestamos):
        if prestamo.estado_actual == 'VENCIDO' or prestamo.dias_restantes <= 3:
            avisos.append({
                'tipo': 'vencido' if prestamo.estado_actual == 'VENCIDO' else 'proximo',
                'texto': 'Devolución vencida.' if prestamo.estado_actual == 'VENCIDO' else 'Tu devolución se acerca.',
                'libro': prestamo.id_reserva.id_ejemplar.id_libro.titulo,
                'fecha': prestamo.fecha_vencimiento
            })

    return avisos


def resumen_estudiante(usuario):
    from app.services.libro_service import catalogo_estudiante

    reservas = mis_reservas(usuario)
    prestamos = mis_prestamos(usuario)
    libros = catalogo_estudiante({})

    return {
        'pendientes': reservas.filter(estado_actual='PENDIENTE').count(),
        'activos': prestamos.exclude(estado='DEVUELTO').count(),
        'vencidos': prestamos.filter(estado_actual='VENCIDO').count(),
        'disponibles': libros.filter(disponibles__gt=0)[:4],
        'recientes': libros.order_by('-fecha_registro', '-pk')[:4],
        'recomendados': libros.filter(
            libroescuelaprofesional__id_escuela_id=usuario.id_escuela_id
        ).distinct()[:4] if usuario.id_escuela_id else libros.none(),
    }


def historial_estudiante(usuario, desde=None, hasta=None, tipo='', estado=''):
    fuentes = [
        (
            'reserva', mis_reservas(usuario),
            'fecha_reserva', 'estado_actual',
            'id_ejemplar__id_libro', 'pk',
            'fecha_limite_recojo'
        ),
        (
            'prestamo', mis_prestamos(usuario),
            'fecha_prestamo', 'estado_actual',
            'id_reserva__id_ejemplar__id_libro',
            'id_reserva_id', 'fecha_vencimiento'
        ),
        (
            'devolucion', mis_devoluciones(usuario),
            'fecha_devolucion', 'condicion_libro',
            'id_prestamo__id_reserva__id_ejemplar__id_libro',
            'id_prestamo__id_reserva_id', 'fecha_devolucion'
        ),
    ]

    columnas = [
        'tipo_evento', 'registro', 'libro_titulo',
        'libro_pk', 'fecha', 'limite',
        'estado_evento', 'reserva_pk'
    ]

    consultas = []

    for nombre, qs, fecha, campo_estado, libro, reserva, limite in fuentes:
        if tipo and tipo != nombre:
            continue

        qs = panel_service.filtrar_periodo(qs, fecha, desde, hasta)

        if estado:
            qs = qs.filter(**{campo_estado: estado})

        consultas.append(
            qs.order_by().annotate(
                tipo_evento=Value(nombre),
                registro=F('pk'),
                libro_titulo=F(libro+'__titulo'),
                libro_pk=F(libro+'_id'),
                fecha=F(fecha),
                limite=F(limite),
                estado_evento=F(campo_estado),
                reserva_pk=F(reserva)
            ).values(*columnas)
        )

    return consultas[0].union(*consultas[1:]).order_by(
        '-fecha', '-registro'
    )


@transaction.atomic
def cambiar_password(usuario, datos):
    from app.forms.usuario_form import CambioPasswordForm

    exigir_estudiante(usuario)

    try:
        actual = Usuario.objects.select_for_update().get(
            pk=usuario.pk,
            rol='ESTUDIANTE',
            estado='ACTIVO'
        )

    except Usuario.DoesNotExist as exc:
        raise ValidationError(
            'Tu cuenta ya no está activa. Vuelve a iniciar sesión.'
        ) from exc

    form = CambioPasswordForm(actual, datos)

    if not form.is_valid():
        raise ValidationError([
            str(error)
            for errores in form.errors.values()
            for error in errores
        ])

    actual = form.save(commit=False)
    actual.save(update_fields=['password'])

    return actual


@transaction.atomic
def estado_estudiante(pk, estado, operador):
    exigir_bibliotecario(operador)

    if estado not in dict(Usuario.ESTADOS):
        raise ValidationError('Estado de cuenta inválido.')

    usuario = Usuario.objects.select_for_update().get(
        pk=pk,
        rol='ESTUDIANTE'
    )

    usuario.estado = estado
    usuario.save(update_fields=['estado'])

    return usuario


@transaction.atomic
def actualizar_fotografia(usuario, datos):
    exigir_estudiante(usuario)

    llave = f'actualizar-foto:{usuario.pk}'

    if not cache.add(llave, True, timeout=15):
        raise ValidationError(
            'Espera unos segundos antes de volver a intentarlo.'
        )

    try:
        actual = Usuario.objects.select_for_update().get(
            pk=usuario.pk,
            rol='ESTUDIANTE',
            estado='ACTIVO'
        )

    except Usuario.DoesNotExist as exc:
        raise ValidationError(
            'Tu cuenta ya no está activa.'
        ) from exc

    if not actual.check_password(datos['password']):
        raise ValidationError(
            'La contraseña actual es incorrecta.'
        )

    fotografia = validar_captura(
        datos['foto_registro'],
        datos['captura_token'],
        datos['consentimiento_facial'],
        exigir_vitalidad=True
    )

    if actual.foto_registro:
        reemplazar_rostro(
            actual.foto_registro,
            fotografia
        )

    else:
        actual.foto_registro = guardar_rostro(
            actual,
            fotografia
        )

        actual.save(update_fields=['foto_registro'])

    return actual