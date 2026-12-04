from django.core.exceptions import ValidationError
from django.db import transaction
from app.models import Devolucion, Ejemplar, Prestamo, Reserva
from app.services.inventario_service import exigir_bibliotecario, movimiento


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
    otra_reserva = Reserva.objects.filter(id_ejemplar=ejemplar, estado='PENDIENTE').exclude(pk=prestamo.id_reserva_id).exists()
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
