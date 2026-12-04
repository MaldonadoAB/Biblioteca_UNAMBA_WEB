
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q

from app.models import Libro, LibroRecomendado
from app.services.inventario_service import exigir_bibliotecario


def recomendaciones_administracion(filtros=None, operador=None):
    """Lista recomendaciones activas e inactivas para el bibliotecario."""
    exigir_bibliotecario(operador)
    filtros = filtros or {}

    qs = (
        LibroRecomendado.objects
        .select_related("id_libro", "id_libro__id_categoria")
        .defer("id_libro__imagen_portada")
        .order_by("-activo", "posicion", "pk")
    )

    q = filtros.get("q", "").strip()[:250]
    if q:
        qs = qs.filter(
            Q(id_libro__titulo__icontains=q)
            | Q(id_libro__autor__icontains=q)
            | Q(id_libro__isbn__icontains=q)
        )

    if filtros.get("estado") in ("1", "0"):
        qs = qs.filter(activo=(filtros["estado"] == "1"))

    return qs


def libros_para_recomendar(filtros=None, operador=None):
    """Libros activos que todavía no tienen una recomendación registrada."""
    exigir_bibliotecario(operador)
    filtros = filtros or {}

    qs = (
        Libro.objects
        .filter(estado=True)
        .filter(recomendacion_inicio__isnull=True)
        .select_related("id_categoria")
        .defer("imagen_portada")
        .order_by("titulo")
    )

    q = filtros.get("q", "").strip()[:250]
    if q:
        qs = qs.filter(
            Q(titulo__icontains=q)
            | Q(autor__icontains=q)
            | Q(isbn__icontains=q)
        )

    return qs


def recomendaciones_visibles():
    """Obtiene únicamente las recomendaciones publicadas."""
    return (
        LibroRecomendado.objects
        .filter(activo=True, id_libro__estado=True)
        .select_related("id_libro", "id_libro__id_categoria")
        .defer("id_libro__imagen_portada")
        .order_by("posicion", "pk")
    )


def _normalizar_posiciones():
    """
    Organiza únicamente las recomendaciones activas.
    Las inactivas no afectan el orden público.
    """
    elementos = list(
        LibroRecomendado.objects
        .select_for_update()
        .filter(activo=True)
        .order_by("posicion", "pk")
    )

    for posicion, elemento in enumerate(elementos, start=1):
        if elemento.posicion != posicion:
            elemento.posicion = posicion
            elemento.save(update_fields=["posicion"])

    return elementos


@transaction.atomic
def agregar_recomendacion(libro_id, operador):
    """Agrega un libro al final de las recomendaciones activas."""
    exigir_bibliotecario(operador)

    try:
        libro = Libro.objects.select_for_update().get(
            pk=libro_id,
            estado=True
        )
    except Libro.DoesNotExist as exc:
        raise ValidationError(
            "Selecciona un libro activo del catálogo."
        ) from exc

    if LibroRecomendado.objects.filter(id_libro=libro).exists():
        raise ValidationError(
            "Este libro ya tiene una recomendación registrada."
        )

    elementos = _normalizar_posiciones()

    return LibroRecomendado.objects.create(
        id_libro=libro,
        posicion=len(elementos) + 1,
        activo=True
    )


@transaction.atomic
def cambiar_estado_recomendacion(pk, activo, operador):
    """
    Al activar: coloca el libro al final.
    Al desactivar: reorganiza las posiciones restantes.
    """
    exigir_bibliotecario(operador)

    if not isinstance(activo, bool):
        raise ValidationError(
            "El estado de la recomendación no es válido."
        )

    try:
        recomendacion = (
            LibroRecomendado.objects
            .select_for_update()
            .get(pk=pk)
        )
    except LibroRecomendado.DoesNotExist as exc:
        raise ValidationError(
            "La recomendación seleccionada ya no existe."
        ) from exc

    if activo:
        if not recomendacion.id_libro.estado:
            raise ValidationError(
                "No puedes publicar una recomendación cuyo libro está inactivo."
            )

        if recomendacion.activo:
            return recomendacion

        elementos = _normalizar_posiciones()

        recomendacion.posicion = len(elementos) + 1
        recomendacion.activo = True

        recomendacion.save(
            update_fields=["posicion", "activo"]
        )

    else:
        if recomendacion.activo:
            recomendacion.activo = False
            recomendacion.save(update_fields=["activo"])

            _normalizar_posiciones()

    return recomendacion


@transaction.atomic
def retirar_recomendacion(pk, operador):
    """Elimina únicamente la recomendación, nunca el libro."""
    exigir_bibliotecario(operador)

    try:
        recomendacion = (
            LibroRecomendado.objects
            .select_for_update()
            .get(pk=pk)
        )
    except LibroRecomendado.DoesNotExist as exc:
        raise ValidationError(
            "La recomendación seleccionada ya no existe."
        ) from exc

    recomendacion.delete()

    _normalizar_posiciones()


@transaction.atomic
def mover_recomendacion(pk, direccion, operador):
    """
    Mueve una recomendación activa una posición hacia arriba o abajo.
    """
    exigir_bibliotecario(operador)

    if direccion not in (-1, 1):
        raise ValidationError(
            "La dirección de movimiento no es válida."
        )

    elementos = _normalizar_posiciones()

    indice = next(
        (i for i, item in enumerate(elementos) if item.pk == pk),
        None
    )

    if indice is None:
        raise ValidationError(
            "Solo puedes ordenar recomendaciones activas."
        )

    nuevo_indice = indice + direccion

    if nuevo_indice < 0 or nuevo_indice >= len(elementos):
        return elementos[indice]

    elementos[indice], elementos[nuevo_indice] = (
        elementos[nuevo_indice],
        elementos[indice]
    )

    for posicion, elemento in enumerate(elementos, start=1):
        elemento.posicion = posicion
        elemento.save(update_fields=["posicion"])

    return next(
        item for item in elementos if item.pk == pk
    )
