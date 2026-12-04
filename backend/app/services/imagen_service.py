import struct
import cv2
import numpy as np
from django.core.exceptions import ValidationError
from app.reconocimiento_facial.deteccion import _dimensiones_jpeg


def preparar_portada(archivo):
    """Validar dimensiones antes de decodificar; guardar un JPEG sin metadatos."""
    if archivo.size > 2_000_000:
        raise ValidationError('La portada debe pesar como máximo 2 MB.')
    datos = archivo.read()
    if datos.startswith(b'\x89PNG\r\n\x1a\n') and len(datos) >= 24:
        ancho, alto = struct.unpack('>II', datos[16:24])
    else:
        ancho, alto = _dimensiones_jpeg(datos)
    if not (1 <= ancho <= 4096 and 1 <= alto <= 4096):
        raise ValidationError('La portada admite hasta 4096 × 4096 píxeles.')
    try:
        imagen = cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error as exc:
        raise ValidationError('No se pudo leer la portada. Usa JPG o PNG.') from exc
    if imagen is None:
        raise ValidationError('No se pudo leer la portada. Usa JPG o PNG.')
    ok, jpeg = cv2.imencode('.jpg', imagen, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not ok:
        raise ValidationError('No se pudo preparar la portada.')
    return jpeg.tobytes()
