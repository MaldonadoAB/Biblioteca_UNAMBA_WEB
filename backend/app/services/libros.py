from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import BooleanField, Case, Count, Q, Value, When
import cv2
import numpy as np

from app.models import Categoria, EscuelaProfesional, Libro, LibroEscuelaProfesional, LibroRecomendado
from app.seguridad import exigir_bibliotecario, id_filtro_valido
from app.services.inventario import agregar_ejemplares


# Catalogo y gestion de libros

def catalogo_estudiante(filtros):
    consulta = consultar_libros(filtros).filter(estado=True).annotate(
        disponibles=Count('ejemplar', filter=Q(ejemplar__estado='DISPONIBLE'), distinct=True),
        tiene_portada=Case(When(imagen_portada__isnull=False, then=Value(True)),
            default=Value(False), output_field=BooleanField()),
    )
    
    if filtros.get('disponibilidad') == 'disponible':
        consulta = consulta.filter(disponibles__gt=0)
    elif filtros.get('disponibilidad') == 'agotado':
        consulta = consulta.filter(disponibles=0)
    return consulta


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


# Preparacion de portadas

MAX_DIMENSION = 4096


MAX_PORTADA_BYTES = 5 * 1024 * 1024


def preparar_portada(archivo):
    """
    Acepta JPG, PNG y WEBP.
    Valida tamaño y dimensiones.
    Convierte todas las imágenes a JPEG para almacenarlas
    en la base de datos sin cambiar sus dimensiones ni recortarlas.
    """

    # 1. Validar tamaño máximo: 5 MB
    if archivo.size > MAX_PORTADA_BYTES:
        raise ValidationError(
            'La portada debe pesar como máximo 5 MB.'
        )

    datos = archivo.read()

    # 2. Identificar formato mediante su firma real
    es_jpeg = datos.startswith(b'\xff\xd8\xff')
    es_png = datos.startswith(b'\x89PNG\r\n\x1a\n')
    es_webp = (
        len(datos) >= 12
        and datos[:4] == b'RIFF'
        and datos[8:12] == b'WEBP'
    )

    if not (es_jpeg or es_png or es_webp):
        raise ValidationError(
            'Formato no válido. Utiliza JPG, PNG o WEBP.'
        )

    # 3. Decodificar imagen conservando transparencia
    try:
        buffer = np.frombuffer(datos, dtype=np.uint8)

        imagen = cv2.imdecode(
            buffer,
            cv2.IMREAD_UNCHANGED
        )

    except cv2.error as exc:
        raise ValidationError(
            'No se pudo leer la portada.'
        ) from exc

    if imagen is None:
        raise ValidationError(
            'La imagen está dañada o no es compatible.'
        )

    # 4. Validar dimensiones originales
    alto, ancho = imagen.shape[:2]

    if not (
        1 <= ancho <= MAX_DIMENSION
        and 1 <= alto <= MAX_DIMENSION
    ):
        raise ValidationError(
            'La portada admite hasta 4096 × 4096 píxeles.'
        )

    # 5. Convertir imágenes en escala de grises
    if len(imagen.shape) == 2:
        imagen = cv2.cvtColor(
            imagen,
            cv2.COLOR_GRAY2BGR
        )

    # 6. Procesar transparencia sobre fondo blanco
    elif len(imagen.shape) == 3 and imagen.shape[2] == 4:

        bgr = imagen[:, :, :3].astype(np.float32)

        alpha = (
            imagen[:, :, 3:4].astype(np.float32) / 255.0
        )

        fondo = np.full_like(bgr, 255.0)

        imagen = (
            bgr * alpha + fondo * (1.0 - alpha)
        ).astype(np.uint8)

    elif len(imagen.shape) != 3 or imagen.shape[2] != 3:
        raise ValidationError(
            'La estructura de la imagen no es compatible.'
        )

    # 7. Convertir a JPEG de alta calidad
    ok, jpeg = cv2.imencode(
        '.jpg',
        imagen,
        [
            cv2.IMWRITE_JPEG_QUALITY, 92,
            cv2.IMWRITE_JPEG_OPTIMIZE, 1
        ]
    )

    if not ok:
        raise ValidationError(
            'No se pudo preparar la portada.'
        )

    return jpeg.tobytes()


# Categorias

@transaction.atomic
def guardar_categoria(datos, operador, pk=None):
    exigir_bibliotecario(operador)
    nombre = datos['nombre'].strip()
    if Categoria.objects.filter(nombre__iexact=nombre).exclude(pk=pk).exists():
        raise ValidationError('Ya existe una categoría con ese nombre.')
    categoria = Categoria.objects.select_for_update().get(pk=pk) if pk else Categoria()
    categoria.nombre, categoria.descripcion = nombre, datos.get('descripcion') or None
    categoria.save()
    return categoria


@transaction.atomic
def estado_categoria(pk, activo, operador):
    exigir_bibliotecario(operador)
    categoria = Categoria.objects.select_for_update().get(pk=pk)
    categoria.estado = activo
    categoria.save(update_fields=['estado'])


# Recomendaciones publicadas

def recomendaciones_administracion(filtros=None, operador=None):
    """Lista recomendaciones activas e inactivas para el bibliotecario."""
    exigir_bibliotecario(operador)
    filtros = filtros or {}

    consulta = (
        LibroRecomendado.objects
        .select_related("id_libro", "id_libro__id_categoria")
        .defer("id_libro__imagen_portada")
        .order_by("-activo", "posicion", "pk")
    )

    busqueda = filtros.get("q", "").strip()[:250]
    if busqueda:
        consulta = consulta.filter(
            Q(id_libro__titulo__icontains=busqueda)
            | Q(id_libro__autor__icontains=busqueda)
            | Q(id_libro__isbn__icontains=busqueda)
        )

    if filtros.get("estado") in ("1", "0"):
        consulta = consulta.filter(activo=(filtros["estado"] == "1"))

    return consulta


def libros_para_recomendar(filtros=None, operador=None):
    """Libros activos que todavía no tienen una recomendación registrada."""
    exigir_bibliotecario(operador)
    filtros = filtros or {}

    consulta = (
        Libro.objects
        .filter(estado=True)
        .filter(recomendacion_inicio__isnull=True)
        .select_related("id_categoria")
        .defer("imagen_portada")
        .order_by("titulo")
    )

    busqueda = filtros.get("q", "").strip()[:250]
    if busqueda:
        consulta = consulta.filter(
            Q(titulo__icontains=busqueda)
            | Q(autor__icontains=busqueda)
            | Q(isbn__icontains=busqueda)
        )

    return consulta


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


# Consultas de consultar_libros

def consultar_libros(filtros):
    consulta = Libro.objects.defer('imagen_portada').select_related('id_categoria').prefetch_related('libroescuelaprofesional_set__id_escuela')
    busqueda = filtros.get('q', '').strip()[:250]
    if busqueda:
        consulta = consulta.filter(Q(titulo__icontains=busqueda) | Q(autor__icontains=busqueda) | Q(isbn__icontains=busqueda))
    if id_filtro_valido(filtros.get('categoria')):
        consulta = consulta.filter(id_categoria_id=filtros['categoria'])
    if id_filtro_valido(filtros.get('escuela')):
        consulta = consulta.filter(libroescuelaprofesional__id_escuela_id=filtros['escuela'])
    if filtros.get('estado') in ('1', '0'):
        consulta = consulta.filter(estado=filtros['estado'] == '1')
    return consulta.annotate(total_ejemplares=Count('ejemplar', distinct=True)).order_by('titulo')
