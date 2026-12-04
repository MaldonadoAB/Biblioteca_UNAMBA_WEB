"""Almacenamiento privado de fotografias faciales."""

import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.utils.text import slugify
from django.core.exceptions import ValidationError


def guardar_rostro(usuario, fotografia):
    nombre = slugify(
        f'{usuario.nombres} {usuario.apellidos}'
    ).replace('-', '_')[:200]

    archivo = f'{usuario.codigo_estudiante}_{nombre}.jpg'
    carpeta = Path(settings.ROSTROS_ROOT)
    ruta = carpeta / archivo

    try:
        carpeta.mkdir(parents=True, exist_ok=True)

        with ruta.open('xb') as imagen:
            imagen.write(fotografia)

    except FileExistsError as exc:
        raise ValidationError(
            'Ya existe una fotografía para este estudiante.'
        ) from exc

    except OSError as exc:
        raise ValidationError(
            'No se pudo guardar la fotografía facial.'
        ) from exc

    return f'rostros/{archivo}'


def obtener_ruta(ruta_relativa):
    if not isinstance(ruta_relativa, str) or not ruta_relativa:
        raise ValidationError(
            'No existe una fotografía registrada.',
            code='sin_foto'
        )

    carpeta = Path(settings.ROSTROS_ROOT).resolve()
    ruta = (carpeta.parent / ruta_relativa).resolve()

    if (
        ruta.parent != carpeta
        or ruta.suffix.lower() != '.jpg'
    ):
        raise ValidationError('Ruta facial inválida.')

    return ruta


def leer_rostro(ruta_relativa):
    ruta = obtener_ruta(ruta_relativa)

    try:
        fotografia = ruta.read_bytes()

    except OSError as exc:
        raise ValidationError(
            'No se encontró la fotografía registrada.',
            code='sin_foto'
        ) from exc

    if not fotografia:
        raise ValidationError(
            'La fotografía registrada está vacía.'
        )

    return fotografia


def eliminar_rostro(ruta):
    if ruta:
        obtener_ruta(ruta).unlink(missing_ok=True)


def reemplazar_rostro(ruta_relativa, fotografia):
    ruta = obtener_ruta(ruta_relativa)
    temporal = None

    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.NamedTemporaryFile(
            dir=ruta.parent,
            suffix='.tmp',
            delete=False
        ) as imagen:
            temporal = Path(imagen.name)
            imagen.write(fotografia)
            imagen.flush()
            os.fsync(imagen.fileno())

        os.replace(temporal, ruta)

    except OSError as exc:
        raise ValidationError(
            'No se pudo actualizar la fotografía facial.'
        ) from exc

    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)