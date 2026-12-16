from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.utils import timezone

from app.models import Devolucion, Ejemplar, Libro, MovimientoInventario, Prestamo, Reserva, Usuario
from app.services.prestamos import consultar_prestamos as prestamos
from app.services.reservas import consultar_reservas as reservas


# Consultas de resumen_biblioteca

def resumen_biblioteca():
    ahora = timezone.now()
    return {
        'libros': Libro.objects.count(),
        'disponibles': Ejemplar.objects.filter(estado='DISPONIBLE').count(),
        'reservas': Reserva.objects.filter(estado='PENDIENTE', fecha_limite_recojo__gt=ahora).count(),
        'prestamos': Prestamo.objects.filter(estado='ACTIVO', fecha_vencimiento__gt=ahora).count(),
        'vencidos': Prestamo.objects.exclude(estado='DEVUELTO').filter(fecha_vencimiento__lte=ahora).count(),
        'estudiantes': Usuario.objects.filter(rol='ESTUDIANTE').count(),
        'stock': list(Ejemplar.objects.values('estado').annotate(total=Count('pk')).order_by('estado')),
        'periodos': list(Prestamo.objects.filter(fecha_prestamo__gte=ahora-timedelta(days=180))
            .annotate(mes=TruncMonth('fecha_prestamo')).values('mes').annotate(total=Count('pk')).order_by('mes')),
        'actividad': MovimientoInventario.objects.select_related('id_ejemplar__id_libro', 'id_usuario_operador')
            .defer('id_ejemplar__id_libro__imagen_portada',
                    'id_usuario_operador__password',
                    'id_usuario_operador__foto_registro')
            .order_by('-fecha_movimiento', '-pk')[:8],
    }


# Consultas de filtrar_periodo

def filtrar_periodo(qs, campo, desde=None, hasta=None):
    zona = ZoneInfo('America/Lima')
    if desde:
        qs = qs.filter(**{campo+'__gte': timezone.make_aware(datetime.combine(desde, time.min), zona)})
    if hasta:
        qs = qs.filter(**{campo+'__lt': timezone.make_aware(datetime.combine(hasta+timedelta(days=1),
                        time.min),
                    zona)})
    return qs


# Consultas de generar_reportes

def generar_reportes(desde=None, hasta=None):
    reservas_periodo = filtrar_periodo(reservas({}), 'fecha_reserva', desde, hasta)
    prestamos_periodo = filtrar_periodo(prestamos({}), 'fecha_prestamo', desde, hasta)
    devoluciones_periodo = filtrar_periodo(Devolucion.objects.all(), 'fecha_devolucion', desde, hasta)
    return {
        'total_reservas': reservas_periodo.count(),
            'total_prestamos': prestamos_periodo.count(),
            'total_devoluciones': devoluciones_periodo.count(),
        'total_vencidos': prestamos_periodo.filter(estado_actual='VENCIDO').count(),
        'solicitados': list(reservas_periodo.values('id_ejemplar__id_libro_id', 'id_ejemplar__id_libro__titulo')
            .annotate(total=Count('pk')).order_by('-total', 'id_ejemplar__id_libro__titulo')[:10]),
        'periodos': list(prestamos_periodo.order_by().annotate(mes=TruncMonth('fecha_prestamo')).values('mes').annotate(total=Count('pk')).order_by('mes')),
        'reservas_estado': list(reservas_periodo.order_by().values('estado_actual').annotate(total=Count('pk')).order_by('estado_actual')),
        'condiciones': list(devoluciones_periodo.order_by().values('condicion_libro').annotate(total=Count('pk')).order_by('condicion_libro')),
        'disponibilidad': list(Ejemplar.objects.values('estado').annotate(total=Count('pk')).order_by('estado')),
        'vencidos': prestamos_periodo.filter(estado_actual='VENCIDO'),
    }
