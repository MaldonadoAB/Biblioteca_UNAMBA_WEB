from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q

from app.models import Ejemplar, Libro, MovimientoInventario, Prestamo, Reserva
from app.seguridad import exigir_bibliotecario


# Movimientos y ejemplares


def movimiento(ejemplar, operador, anterior, motivo, observacion=''):
    MovimientoInventario.objects.create(
        id_ejemplar=ejemplar, id_usuario_operador=operador,
        estado_anterior=anterior, estado_nuevo=ejemplar.estado,
        motivo=motivo, observacion=observacion or None,
    )


@transaction.atomic
def agregar_ejemplares(libro_id, cantidad, ubicacion, operador):
    exigir_bibliotecario(operador)
    if not isinstance(cantidad, int) or not 1 <= cantidad <= 100:
        raise ValidationError('Agrega entre 1 y 100 ejemplares.')
    libro = Libro.objects.select_for_update().get(pk=libro_id)
    if not libro.estado:
        raise ValidationError('El libro está desactivado.')
    creados = []
    for _ in range(cantidad):
        ejemplar = Ejemplar.objects.create(id_libro=libro, codigo_inventario='UNAMBA-' + uuid4().hex[:20].upper(),
                                           ubicacion=ubicacion or None, estado='DISPONIBLE')
        movimiento(ejemplar, operador, 'DISPONIBLE', 'AJUSTE', 'Alta de ejemplar')
        creados.append(ejemplar)
    return creados


@transaction.atomic
def editar_ejemplar(pk, ubicacion, estado, operador):
    exigir_bibliotecario(operador)
    ejemplar = Ejemplar.objects.select_for_update().get(pk=pk)
    if estado not in dict(Ejemplar.ESTADOS):
        raise ValidationError('Estado de ejemplar inválido.')
    prestado = Prestamo.objects.filter(id_reserva__id_ejemplar=ejemplar).exclude(estado='DEVUELTO').exists()
    reservado = Reserva.objects.filter(id_ejemplar=ejemplar, estado='PENDIENTE').exists()
    obligatorio = 'PRESTADO' if prestado else 'RESERVADO' if reservado else None
    if obligatorio and estado != obligatorio:
        raise ValidationError('Este ejemplar tiene una reserva o préstamo activo. Utiliza ese módulo para liberarlo.')
    if not obligatorio and estado in ('RESERVADO', 'PRESTADO'):
        raise ValidationError('Los estados reservado y prestado se asignan desde sus operaciones.')
    anterior = ejemplar.estado
    cambio_ubicacion = (ejemplar.ubicacion or '') != (ubicacion or '')
    ejemplar.ubicacion, ejemplar.estado = ubicacion or None, estado
    ejemplar.save(update_fields=['ubicacion', 'estado'])
    if anterior != estado or cambio_ubicacion:
        movimiento(ejemplar, operador, anterior, 'AJUSTE', 'Edición de estado o ubicación')
    return ejemplar


# Consultas de consultar_ejemplares

def consultar_ejemplares(filtros):
    consulta = Ejemplar.objects.select_related('id_libro').defer('id_libro__imagen_portada')
    if filtros.get('q'):
        consulta = consulta.filter(Q(codigo_inventario__icontains=filtros['q']) | Q(id_libro__titulo__icontains=filtros['q']))
    if filtros.get('estado') in dict(Ejemplar.ESTADOS):
        consulta = consulta.filter(estado=filtros['estado'])
    return consulta.order_by('codigo_inventario')
