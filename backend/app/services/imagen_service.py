
import cv2
import numpy as np

from django.core.exceptions import ValidationError


MAX_PORTADA_BYTES = 5 * 1024 * 1024
MAX_DIMENSION = 4096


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
