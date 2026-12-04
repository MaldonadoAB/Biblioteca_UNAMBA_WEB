
"""Deteccion pasiva de suplantacion mediante OpenCV y DeepFace ONNX."""

import os
import threading
from pathlib import Path

import cv2
import numpy as np
from django.core.exceptions import ValidationError

from .deteccion import detectar_rostros, mejorar_iluminacion

_lock = threading.Lock()
_modelo = None


def comprobar_vitalidad(fotografia):
    global _modelo

    if not isinstance(fotografia, (bytes, bytearray, memoryview)):
        raise ValidationError('Repite la captura de tu rostro.')

    if not fotografia:
        raise ValidationError('Repite la captura de tu rostro.')

    imagen = cv2.imdecode(
        np.frombuffer(fotografia, np.uint8),
        cv2.IMREAD_COLOR
    )

    if imagen is None:
        raise ValidationError('Repite la captura de tu rostro.')

    rostros = detectar_rostros(
        mejorar_iluminacion(imagen)
    )

    if len(rostros) != 1:
        raise ValidationError('Debe aparecer un solo rostro.')

    os.environ.setdefault(
        'DEEPFACE_HOME',
        str(Path(__file__).resolve().parents[3] / 'env')
    )

    with _lock:
        if _modelo is None:
            from deepface.models.spoofing.onnx.FasNet import Fasnet
            _modelo = Fasnet()

        real, confianza = _modelo.analyze(
            imagen,
            tuple(map(int, rostros[0]))
        )

    if not real or not np.isfinite(confianza) or confianza < .80:
        raise ValidationError(
            'No se pudo confirmar un rostro real. '
            'Usa la cámara directamente y mejora la iluminación.'
        )
