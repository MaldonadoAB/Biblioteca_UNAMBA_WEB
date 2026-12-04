
"""Comparacion facial 1:1 mediante DeepFace y Facenet512."""

import os
import threading
from pathlib import Path

import cv2
import numpy as np

MODELO = 'Facenet512'
_comparacion_lock = threading.Lock()


def _preparar_imagen(valor):
    """Preparar una fotografia para la comparacion facial."""

    if isinstance(valor, (str, Path)):
        ruta = Path(valor)

        if not ruta.is_file():
            raise ValueError(
                'No se encontró la fotografía registrada.'
            )

        valor = ruta.read_bytes()

    if isinstance(valor, (bytes, bytearray, memoryview)):
        valor = cv2.imdecode(
            np.frombuffer(valor, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

    if not isinstance(valor, np.ndarray) or valor.size == 0:
        raise ValueError(
            'Fotografía de comparación inválida.'
        )

    return valor


def comparar_fotografias(registrada, nueva):
    """Comparar la fotografia registrada con una nueva captura."""

    os.environ.setdefault(
        'DEEPFACE_HOME',
        str(Path(__file__).resolve().parents[3] / 'env')
    )

    from deepface import DeepFace

    imagen_registrada = _preparar_imagen(registrada)
    imagen_nueva = _preparar_imagen(nueva)

    with _comparacion_lock:
        resultado = DeepFace.verify(
            img1_path=imagen_registrada,
            img2_path=imagen_nueva,
            model_name=MODELO,
            detector_backend='opencv',
            distance_metric='cosine',
            enforce_detection=True,
            align=True,
        )

    return resultado
