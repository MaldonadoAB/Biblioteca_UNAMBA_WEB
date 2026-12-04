from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import BooleanField, Case, Count, Q, Value, When
from app.models import EscuelaProfesional, Libro, LibroEscuelaProfesional
from app.services.inventario_service import agregar_ejemplares, exigir_bibliotecario


def catalogo_estudiante(filtros):
    from app.services.panel_service import libros
    qs = libros(filtros).filter(estado=True).annotate(
        disponibles=Count('ejemplar', filter=Q(ejemplar__estado='DISPONIBLE'), distinct=True),
        tiene_portada=Case(When(imagen_portada__isnull=False, then=Value(True)),
            default=Value(False), output_field=BooleanField()),
    )
    if filtros.get('disponibilidad') == 'disponible':
        qs = qs.filter(disponibles__gt=0)
    elif filtros.get('disponibilidad') == 'agotado':
        qs = qs.filter(disponibles=0)
    return qs


@transaction.atomic
def guardar_libro(datos, operador, pk=None):
    exigir_bibliotecario(operador)
    libro = Libro.objects.select_for_update().get(pk=pk) if pk else Libro()
    categoria_anterior = libro.id_categoria_id
    for campo in ('titulo', 'autor', 'isbn', 'id_categoria', 'editorial', 'anio_publicacion', 'descripcion'):
        setattr(libro, campo, datos.get(campo))
    if not libro.id_categoria.estado and (not pk or libro.id_categoria_id != categoria_anterior):
        raise ValidationError('Selecciona una categoría activa.')
    if datos.get('portada') is not None:
        libro.imagen_portada = datos['portada']
    elif datos.get('quitar_portada'):
        libro.imagen_portada = None
    libro.save()
    ids = {escuela.pk for escuela in datos.get('escuelas', [])}
    actuales = set(LibroEscuelaProfesional.objects.filter(id_libro=libro).values_list('id_escuela_id', flat=True))
    nuevas = ids - actuales
    if EscuelaProfesional.objects.filter(pk__in=nuevas, estado=True).count() != len(nuevas):
        raise ValidationError('Selecciona escuelas activas.')
    # Solo se retiran asociaciones que el operador quitó expresamente al editar.
    LibroEscuelaProfesional.objects.filter(id_libro=libro, id_escuela_id__in=actuales - ids).delete()
    for escuela_id in ids - actuales:
        LibroEscuelaProfesional.objects.create(id_libro=libro, id_escuela_id=escuela_id)
    if not pk and datos.get('cantidad_ejemplares'):
        agregar_ejemplares(libro.pk, datos['cantidad_ejemplares'], datos.get('ubicacion', ''), operador)
    return libro


@transaction.atomic
def estado_libro(pk, activo, operador):
    exigir_bibliotecario(operador)
    libro = Libro.objects.select_for_update().get(pk=pk)
    libro.estado = activo
    libro.save(update_fields=['estado'])


