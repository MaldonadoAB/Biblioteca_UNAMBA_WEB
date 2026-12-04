"""Comparacion facial 1:1 mediante DeepFace y el modelo existente Facenet512."""
import os
import threading
from pathlib import Path

import cv2
import numpy as np

MODELO = 'Facenet512'
_comparacion_lock = threading.Lock()


def comparar_fotografias(registrada, nueva):
    """Comparación de dos fotografías; no se llama desde el registro ni login.

    Admite rutas del script original o arrays BGR de OpenCV. Para un LONGBLOB,
    se decodifican sus bytes en memoria antes de pasarlos a DeepFace.
    """
    # Caché del modelo dentro del entorno existente, sin carpetas de fotos.
    os.environ.setdefault('DEEPFACE_HOME', str(Path(__file__).resolve().parents[3] / 'env'))
    from deepface import DeepFace

    def imagen(valor):
        if isinstance(valor, (bytes, bytearray, memoryview)):
            resultado = cv2.imdecode(np.frombuffer(valor, dtype=np.uint8), cv2.IMREAD_COLOR)
            if resultado is None:
                raise ValueError('Fotografía de comparación inválida.')
            return resultado
        return valor

    # Evitar inicializaciones simultáneas y limitar el trabajo de la prueba.
    with _comparacion_lock:
        return DeepFace.verify(
            img1_path=imagen(registrada), img2_path=imagen(nueva),
            model_name=MODELO, detector_backend='opencv', distance_metric='cosine',
            enforce_detection=True, align=True,
        )
