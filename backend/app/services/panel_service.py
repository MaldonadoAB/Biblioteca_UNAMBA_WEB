from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from django.db.models import Case, CharField, Count, F, Q, Value, When
from django.db.models.functions import TruncMonth
from django.utils import timezone
from app.models import Devolucion, Ejemplar, Libro, MovimientoInventario, Prestamo, Reserva, Usuario


def id_filtro_valido(valor):
    return (isinstance(valor, str) and 1 <= len(valor) <= 10 and valor.isascii()
            and valor.isdecimal() and 0 < int(valor) <= 2147483647)


def libros(filtros):
    qs = Libro.objects.defer('imagen_portada').select_related('id_categoria').prefetch_related('libroescuelaprofesional_set__id_escuela')
    q = filtros.get('q', '').strip()[:250]
    if q:
        qs = qs.filter(Q(titulo__icontains=q) | Q(autor__icontains=q) | Q(isbn__icontains=q))
    if id_filtro_valido(filtros.get('categoria')):
        qs = qs.filter(id_categoria_id=filtros['categoria'])
    if id_filtro_valido(filtros.get('escuela')):
        qs = qs.filter(libroescuelaprofesional__id_escuela_id=filtros['escuela'])
    if filtros.get('estado') in ('1', '0'):
        qs = qs.filter(estado=filtros['estado'] == '1')
    return qs.annotate(total_ejemplares=Count('ejemplar', distinct=True)).order_by('titulo')


def ejemplares(filtros):
    qs = Ejemplar.objects.select_related('id_libro').defer('id_libro__imagen_portada')
    if filtros.get('q'):
        qs = qs.filter(Q(codigo_inventario__icontains=filtros['q']) | Q(id_libro__titulo__icontains=filtros['q']))
    if filtros.get('estado') in dict(Ejemplar.ESTADOS):
        qs = qs.filter(estado=filtros['estado'])
    return qs.order_by('codigo_inventario')


def reservas(filtros):
    qs = Reserva.objects.select_related('id_usuario', 'id_ejemplar__id_libro').defer(
        'id_usuario__password', 'id_usuario__foto_registro', 'id_ejemplar__id_libro__imagen_portada')
    qs = qs.annotate(estado_actual=Case(When(estado='PENDIENTE', fecha_limite_recojo__lte=timezone.now(),
        then=Value('VENCIDA')), default=F('estado'), output_field=CharField()))
    if filtros.get('q'):
        q = filtros['q']
        qs = qs.filter(Q(id_usuario__codigo_estudiante__icontains=q) | Q(id_usuario__nombres__icontains=q)
                       | Q(id_usuario__apellidos__icontains=q) | Q(id_ejemplar__id_libro__titulo__icontains=q))
    if filtros.get('estado') in dict(Reserva.ESTADOS):
        qs = qs.filter(estado_actual=filtros['estado'])
    return qs.order_by('-fecha_reserva', '-pk')


def prestamos(filtros):
    qs = Prestamo.objects.select_related('id_reserva__id_usuario', 'id_reserva__id_ejemplar__id_libro').defer(
        'id_reserva__id_usuario__password', 'id_reserva__id_usuario__foto_registro',
        'id_reserva__id_ejemplar__id_libro__imagen_portada')
    qs = qs.annotate(estado_actual=Case(When(estado='ACTIVO', fecha_vencimiento__lte=timezone.now(),
        then=Value('VENCIDO')), default=F('estado'), output_field=CharField()))
    if filtros.get('q'):
        q = filtros['q']
        qs = qs.filter(Q(id_reserva__id_usuario__codigo_estudiante__icontains=q)
            | Q(id_reserva__id_usuario__nombres__icontains=q) | Q(id_reserva__id_usuario__apellidos__icontains=q)
            | Q(id_reserva__id_ejemplar__id_libro__titulo__icontains=q))
    if filtros.get('estado') in dict(Prestamo.ESTADOS):
        qs = qs.filter(estado_actual=filtros['estado'])
    return qs.order_by('-fecha_prestamo', '-pk')


def estudiantes(filtros):
    qs = Usuario.objects.filter(rol='ESTUDIANTE').defer('password', 'foto_registro').select_related('id_escuela')
    if filtros.get('q'):
        q = filtros['q']
        qs = qs.filter(Q(codigo_estudiante__icontains=q) | Q(nombres__icontains=q)
                       | Q(apellidos__icontains=q) | Q(correo__icontains=q))
    if id_filtro_valido(filtros.get('escuela')):
        qs = qs.filter(id_escuela_id=filtros['escuela'])
    if filtros.get('estado') in dict(Usuario.ESTADOS):
        qs = qs.filter(estado=filtros['estado'])
    return qs.order_by('apellidos', 'nombres')


def resumen():
    now = timezone.now()
    return {
        'libros': Libro.objects.count(),
        'disponibles': Ejemplar.objects.filter(estado='DISPONIBLE').count(),
        'reservas': Reserva.objects.filter(estado='PENDIENTE', fecha_limite_recojo__gt=now).count(),
        'prestamos': Prestamo.objects.filter(estado='ACTIVO', fecha_vencimiento__gt=now).count(),
        'vencidos': Prestamo.objects.exclude(estado='DEVUELTO').filter(fecha_vencimiento__lte=now).count(),
        'estudiantes': Usuario.objects.filter(rol='ESTUDIANTE').count(),
        'stock': list(Ejemplar.objects.values('estado').annotate(total=Count('pk')).order_by('estado')),
        'periodos': list(Prestamo.objects.filter(fecha_prestamo__gte=now-timedelta(days=180))
            .annotate(mes=TruncMonth('fecha_prestamo')).values('mes').annotate(total=Count('pk')).order_by('mes')),
        'actividad': MovimientoInventario.objects.select_related('id_ejemplar__id_libro', 'id_usuario_operador')
            .defer('id_ejemplar__id_libro__imagen_portada', 'id_usuario_operador__password', 'id_usuario_operador__foto_registro')
            .order_by('-fecha_movimiento', '-pk')[:8],
    }


def filtrar_periodo(qs, campo, desde=None, hasta=None):
    zona = ZoneInfo('America/Lima')
    if desde:
        qs = qs.filter(**{campo+'__gte': timezone.make_aware(datetime.combine(desde, time.min), zona)})
    if hasta:
        qs = qs.filter(**{campo+'__lt': timezone.make_aware(datetime.combine(hasta+timedelta(days=1), time.min), zona)})
    return qs


def reportes(desde=None, hasta=None):
    r = filtrar_periodo(reservas({}), 'fecha_reserva', desde, hasta)
    p = filtrar_periodo(prestamos({}), 'fecha_prestamo', desde, hasta)
    d = filtrar_periodo(Devolucion.objects.all(), 'fecha_devolucion', desde, hasta)
    return {
        'total_reservas': r.count(), 'total_prestamos': p.count(), 'total_devoluciones': d.count(),
        'total_vencidos': p.filter(estado_actual='VENCIDO').count(),
        'solicitados': list(r.values('id_ejemplar__id_libro_id', 'id_ejemplar__id_libro__titulo')
            .annotate(total=Count('pk')).order_by('-total', 'id_ejemplar__id_libro__titulo')[:10]),
        'periodos': list(p.order_by().annotate(mes=TruncMonth('fecha_prestamo')).values('mes').annotate(total=Count('pk')).order_by('mes')),
        'reservas_estado': list(r.order_by().values('estado_actual').annotate(total=Count('pk')).order_by('estado_actual')),
        'condiciones': list(d.order_by().values('condicion_libro').annotate(total=Count('pk')).order_by('condicion_libro')),
        'disponibilidad': list(Ejemplar.objects.values('estado').annotate(total=Count('pk')).order_by('estado')),
        'vencidos': p.filter(estado_actual='VENCIDO'),
    }
