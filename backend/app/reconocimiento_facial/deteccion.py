
"""Decodificacion, deteccion, calidad y recorte facial con OpenCV."""

import base64
import binascii
import math
import struct
import threading

import cv2
import numpy as np
from django.core.exceptions import ValidationError

MAX_BYTES = 600_000
PREFIJO_JPEG = 'data:image/jpeg;base64,'
_detectores = threading.local()


def codificar_fotografia(imagen):
    """JPEG sin metadatos listo para su almacenamiento."""
    correcto, jpeg = cv2.imencode(
        '.jpg', imagen, [cv2.IMWRITE_JPEG_QUALITY, 90]
    )
    if not correcto:
        raise ValidationError(
            'No se pudo preparar la fotografía para el registro.'
        )
    return jpeg.tobytes()


def mejorar_iluminacion(imagen):
    lab = cv2.cvtColor(imagen, cv2.COLOR_BGR2LAB)
    luz, a, b = cv2.split(lab)
    luz = cv2.createCLAHE(
        clipLimit=2.0, tileGridSize=(8, 8)
    ).apply(luz)
    return cv2.cvtColor(
        cv2.merge((luz, a, b)), cv2.COLOR_LAB2BGR
    )


def detectar_rostros(imagen):
    if not hasattr(_detectores, 'frontal'):
        _detectores.frontal = cv2.CascadeClassifier(
            cv2.data.haarcascades
            + 'haarcascade_frontalface_default.xml'
        )

    if _detectores.frontal.empty():
        raise RuntimeError(
            'No se pudo cargar el detector facial de OpenCV.'
        )

    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)

    return _detectores.frontal.detectMultiScale(
        gris,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80)
    )


def _dimensiones_jpeg(datos):
    """Limitar las dimensiones antes de descomprimir imágenes no confiables."""

    if not datos.startswith(b'\xff\xd8'):
        raise ValidationError(
            'La fotografía debe ser una imagen JPEG válida.'
        )

    pos = 2

    while pos + 4 <= len(datos):
        if datos[pos] != 0xFF:
            break

        while pos < len(datos) and datos[pos] == 0xFF:
            pos += 1

        if pos >= len(datos):
            break

        marca = datos[pos]
        pos += 1

        if marca in (0xDA, 0xD9):
            break

        if marca in (0x01, 0xD8) or 0xD0 <= marca <= 0xD7:
            continue

        if pos + 2 > len(datos):
            break

        largo = int.from_bytes(datos[pos:pos + 2], 'big')

        if largo < 2 or pos + largo > len(datos):
            break

        if marca in (0xC0, 0xC1, 0xC2) and largo >= 8:
            alto, ancho = struct.unpack(
                '>HH', datos[pos + 3:pos + 7]
            )
            return ancho, alto

        pos += largo

    raise ValidationError(
        'No se pudo leer la fotografía. Repite la captura.'
    )


def decodificar_fotografia(foto):
    if not isinstance(foto, str) or not foto.startswith(PREFIJO_JPEG):
        raise ValidationError(
            'Debes capturar una fotografía facial válida.'
        )

    codificada = foto[len(PREFIJO_JPEG):]

    if len(codificada) > 4 * math.ceil(MAX_BYTES / 3):
        raise ValidationError(
            'La fotografía supera el tamaño permitido.'
        )

    try:
        datos = base64.b64decode(codificada, validate=True)

    except (ValueError, binascii.Error) as exc:
        raise ValidationError(
            'La fotografía está dañada. Repite la captura.'
        ) from exc

    if not datos or len(datos) > MAX_BYTES:
        raise ValidationError(
            'La fotografía está vacía o supera el tamaño permitido.'
        )

    ancho, alto = _dimensiones_jpeg(datos)

    if not (320 <= ancho <= 1280 and 240 <= alto <= 960):
        raise ValidationError(
            'La cámara debe capturar entre 320×240 y 1280×960 píxeles.'
        )

    try:
        imagen = cv2.imdecode(
            np.frombuffer(datos, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

    except cv2.error as exc:
        raise ValidationError(
            'La fotografía no se pudo abrir.'
        ) from exc

    if imagen is None or imagen.shape[:2] != (alto, ancho):
        raise ValidationError(
            'La fotografía no es válida.'
        )

    return imagen


def analizar_fotografia(foto):
    imagen = decodificar_fotografia(foto)
    rostros = detectar_rostros(mejorar_iluminacion(imagen))

    h, w = imagen.shape[:2]

    cajas = [
        dict(
            x=int(x) / w,
            y=int(y) / h,
            ancho=int(a) / w,
            alto=int(b) / h
        )
        for x, y, a, b in rostros[:5]
    ]

    def rechazar(mensaje):
        # Dibujar el rostro aunque no esté bien colocado.
        raise ValidationError(
            mensaje,
            params={'rostros': cajas}
        )

    if len(rostros) != 1:
        rechazar(
            'No veo tu rostro. Mira a la cámara.'
            if not len(rostros)
            else 'Debe aparecer un solo rostro.'
        )

    x, y, ancho, alto = map(int, rostros[0])

    centro_x = (x + ancho / 2) / w
    centro_y = (y + alto / 2) / h

    if abs(centro_x - .5) > .09 or abs(centro_y - .5) > .10:
        rechazar('Centra tu rostro en la guía.')

    if not (.22 <= ancho / w <= .55 and .28 <= alto / h <= .72):
        rechazar(
            'Acércate un poco.'
            if ancho / w < .22
            else 'Aléjate un poco.'
        )

    rostro = cv2.cvtColor(
        imagen[y:y + alto, x:x + ancho],
        cv2.COLOR_BGR2GRAY
    )

    # Evaluar la iluminación original del rostro.
    luz = float(rostro.mean())

    if luz < 65 or np.mean(rostro < 35) > .30:
        rechazar(
            'Falta iluminación. Busca una luz frontal.'
        )

    if luz > 210 or np.mean(rostro > 240) > .25:
        rechazar(
            'Hay demasiada luz. Evita los reflejos.'
        )

    if (
        float(rostro.std()) < 15
        or cv2.Laplacian(rostro, cv2.CV_64F).var() < 45
    ):
        rechazar(
            'La imagen está borrosa. Mantente quieto.'
        )

    huella = cv2.resize(
        rostro,
        (16, 16),
        interpolation=cv2.INTER_AREA
    )

    return imagen, [
        centro_x,
        centro_y,
        ancho / w,
        alto / h
    ], huella


def recortar_rostro(imagen, caja):
    """Recortar el rostro y preparar una fotografía de 256×256."""

    h, w = imagen.shape[:2]
    cx, cy, ancho, alto = caja

    cx = int(cx * w)
    cy = int(cy * h)

    # Conservar un pequeño margen alrededor del rostro.
    lado = int(max(ancho * w, alto * h) * 1.30)
    lado = min(lado, w, h)

    if lado <= 0:
        raise ValidationError(
            'No se pudo calcular el tamaño del rostro.'
        )

    # Mantener el recorte dentro de la imagen.
    x = max(0, min(cx - lado // 2, w - lado))
    y = max(0, min(cy - lado // 2, h - lado))

    rostro = imagen[y:y + lado, x:x + lado]

    if rostro.size == 0:
        raise ValidationError(
            'No se pudo recortar el rostro.'
        )

    interpolacion = (
        cv2.INTER_AREA
        if lado >= 256
        else cv2.INTER_CUBIC
    )

    return cv2.resize(
        rostro,
        (256, 256),
        interpolation=interpolacion
    )
