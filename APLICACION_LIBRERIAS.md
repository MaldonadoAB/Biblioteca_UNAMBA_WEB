# Aplicación de las librerías en el código
## Biblioteca Inteligente UNAMBA

Esta guía explica cómo se utilizan las principales librerías del proyecto dentro del código del reconocimiento facial y su integración con las operaciones de la biblioteca.

## 1. OpenCV

**Archivo:** `backend/app/reconocimiento_facial/deteccion_rostro.py`

```python
import cv2
```

Se utiliza para detectar rostros mediante Haar Cascade:

```python
_detectores.frontal = cv2.CascadeClassifier(
    cv2.data.haarcascades
    + 'haarcascade_frontalface_default.xml'
)
```

Convierte la imagen a escala de grises para realizar la detección:

```python
gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
```

Redimensiona el rostro recortado:

```python
return cv2.resize(
    rostro,
    (256, 256),
    interpolation=interpolacion
)
```

**Para explicar:** OpenCV permite detectar, evaluar y preparar el rostro antes de realizar la comparación facial.

## 2. NumPy

**Archivo:** `backend/app/reconocimiento_facial/deteccion_rostro.py`

```python
import numpy as np
```

Convierte los datos de una fotografía en un arreglo numérico:

```python
np.frombuffer(datos, dtype=np.uint8)
```

También facilita la evaluación de la iluminación:

```python
luz = float(rostro.mean())
```

**Para explicar:** NumPy permite representar las imágenes como matrices y realizar cálculos sobre sus píxeles.

## 3. DeepFace y FaceNet512

**Archivo:** `backend/app/reconocimiento_facial/comparacion_rostros.py`

```python
from deepface import DeepFace

MODELO = 'Facenet512'
```

El reconocimiento facial se ejecuta mediante:

```python
resultado = DeepFace.verify(
    img1_path=imagen_registrada,
    img2_path=imagen_nueva,
    model_name=MODELO,
    detector_backend='opencv',
    distance_metric='cosine',
    enforce_detection=True,
    align=True,
)
```

- `img1_path`: fotografía registrada.
- `img2_path`: fotografía recién capturada.
- `model_name`: modelo FaceNet512.
- `distance_metric`: distancia coseno entre las representaciones faciales.
- `enforce_detection`: exige la detección de un rostro.
- `align`: habilita la alineación facial.

El resultado contiene la coincidencia (`verified`), distancia (`distance`), umbral (`threshold`) y modelo.

**Para explicar:** DeepFace utiliza FaceNet512, un modelo preentrenado, para representar las características faciales mediante 512 valores y verificar si dos rostros pertenecen a una misma persona.

## 4. ONNX Runtime y FasNet

**Archivo:** `backend/app/reconocimiento_facial/deteccion_suplantacion.py`

La integración del modelo FasNet es:

```python
from deepface.models.spoofing.onnx.FasNet import Fasnet

_modelo = Fasnet()
```

Se analiza el rostro:

```python
real, confianza = _modelo.analyze(
    imagen,
    tuple(map(int, rostros[0]))
)
```

El código requiere una clasificación positiva como rostro real y una confianza mínima de 0.80 cuando se exige vitalidad.

**Para explicar:** FasNet se ejecuta mediante ONNX Runtime y ayuda a detectar intentos de suplantación. ONNX Runtime se utiliza indirectamente a través del modelo. Esta comprobación no garantiza una seguridad absoluta.

## 5. Django

**Archivo:** `backend/app/views/reconocimiento_facial.py`

```python
from django.http import JsonResponse
from django.views.decorators.http import require_POST
```

Django recibe las solicitudes del navegador y devuelve los resultados:

```python
return JsonResponse({
    'coincide': coincide,
    'mensaje': 'Identidad confirmada.' if coincide
        else 'El rostro no coincide. Inténtalo de nuevo.',
})
```

**Para explicar:** Django coordina las solicitudes, los formularios, las sesiones, los permisos, el procesamiento facial y las operaciones de la biblioteca.

## 6. Otras librerías

| Librería o módulo | Aplicación en el código |
|---|---|
| `hashlib` | Genera un hash SHA-256 de la captura para comprobar su integridad. |
| `base64` | Decodifica las imágenes enviadas desde el navegador. |
| `pathlib` | Gestiona las rutas de las fotografías almacenadas. |
| `os` | Administra archivos y variables de entorno. |
| `threading` | Controla el acceso concurrente a los modelos faciales. |
| `tempfile` | Gestiona archivos temporales al reemplazar fotografías. |
| `mysqlclient` | Permite que el ORM de Django se comunique con MySQL. |
| `python-dotenv` | Carga la configuración del archivo .env. |

Los módulos como hashlib, base64, pathlib, os, threading y tempfile forman parte de la biblioteca estándar de Python.

## 7. Integración de las librerías

```mermaid
flowchart TD
    A[JavaScript: captura] --> B[Django: recibe la solicitud]
    B --> C[OpenCV y NumPy: detección y preparación]
    C --> D{¿Se exige vitalidad?}
    D -->|Sí| E[FasNet y ONNX Runtime]
    D -->|No| F[DeepFace y FaceNet512: comparación 1:1]
    E -->|Rostro aceptado| F
    E -->|Rostro rechazado| G[Repetir o rechazar captura]
    F --> H{¿Coincide?}
    H -->|Sí| I[Django: permite confirmar la operación]
    H -->|No| G
    I --> J[MySQL: registra la operación y evidencia]
```

Este diagrama resume el flujo de verificación de una identidad registrada. La vitalidad se exige en reservas y actualización de fotografía, no en el registro inicial ni el recojo, según el código revisado.

## 8. Ubicación de las librerías

Las dependencias se declaran en:

```text
backend/requirements.txt
```

El entorno virtual de la instalación local está en:

```text
env/env/Lib/site-packages/
```

Para visualizar las librerías instaladas desde PowerShell:

```powershell
.\env\env\Scripts\Activate.ps1
python -m pip list
```

## Resumen para la exposición

OpenCV detecta y prepara el rostro, NumPy permite procesar sus píxeles, DeepFace con FaceNet512 verifica si coincide con la identidad registrada y FasNet con ONNX Runtime ayuda a detectar suplantaciones cuando se requiere vitalidad. Django integra estas herramientas con las reservas y el recojo de libros, mientras que MySQL conserva las referencias y evidencias de las operaciones.

**Fuente:** código fuente y documentación de Biblioteca Inteligente UNAMBA compartidos en la conversación.
