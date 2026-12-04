# Arquitectura actual observada

**Fecha de revisión:** 4 de diciembre de 2026  
**Estado:** aplicación web Django MVT con MySQL; no es todavía un frontend REST desacoplado ni un despliegue Docker de cuatro servicios.

## Vista general

```text
Navegador
   │ HTTP / HTML de plantillas Django
   ▼
backend/config + app (un solo proceso Django)
   ├── vistas y formularios MVT
   ├── servicios de negocio
   ├── modelos Django / ORM ───────── MySQL existente
   └── app/reconocimiento_facial (OpenCV + DeepFace + vitalidad)
             └── guarda archivos en la carpeta rostros configurada
```

No se encontró `docker-compose.yml`, proceso FastAPI, cliente REST entre Django y un servicio facial, o paquete separado `facial-service`. La detección, verificación, vitalidad y almacenamiento facial están implementados en `backend/app/reconocimiento_facial/` y Django los invoca directamente.

## Capas que sí se observan

- **Presentación:** 46 plantillas HTML Django en `frontend/templates/`, con estilos y scripts separados en `frontend/static/`.
- **Controladores:** vistas organizadas por funcionalidad en `backend/app/views/`.
- **Formularios:** validación y captura de entrada en `backend/app/forms/`.
- **Negocio:** servicios para usuario, estudiante, reservas, préstamos, devoluciones, inventario, libros, categorías, paneles y reportes.
- **Datos:** 11 modelos Django en `backend/app/models/` y conexión MySQL desde `backend/config/settings.py`.
- **Biometría:** módulo Python local, no servicio aparte.

La separación por archivos es útil para mantenimiento; las plantillas siguen acopladas a Django por etiquetas y contextos de servidor. No se hallaron controladores DRF/APIView o contratos REST en el árbol inspeccionado.

## Enrutamiento

`backend/config/urls.py` es el URLconf raíz y delega con `include()` a:

- `backend/app/urls/public.py`
- `backend/app/urls/estudiante.py`
- `backend/app/urls/bibliotecario.py`

El panel bibliotecario incluye rutas temporales de desarrollo; no deben confundirse con autenticación bibliotecaria normal y conviene auditar su exposición antes de desplegar.

## Conexión y esquema de datos

`settings.py` carga el `.env` de la raíz con `python-dotenv`. La conexión usa variables `DB_*`; en el código revisado los valores por defecto incluyen la base `biblioteca_unamba`, host loopback y puerto 3307. Los valores de usuario/contraseña no se reproducen en este documento. `.env.example`, en cambio, indica puerto 3306, así que hay discrepancia documental.

Los modelos no administrados apuntan a las tablas existentes. El SQL define 11 tablas de negocio y `usuario.foto_registro LONGBLOB`; el modelo actual `Usuario` declara `foto_registro` como `CharField(max_length=255)`. El servicio de almacenamiento guarda archivos de rostro en `ROSTROS_ROOT` (`<raíz>/rostros`) y en MySQL guarda una ruta `rostros/...`. Ese cambio de contrato no está reflejado en el SQL de referencia y exige confirmar el esquema real antes de escribir/leer fotos.

No consta una migración segura en `docs/` para datos BLOB existentes. No ejecutar el script SQL completo ni cambiar el campo en una BD con información existente sin respaldo, compatibilidad verificada y aprobación.

## Flujo facial actual

1. El JavaScript del navegador obtiene fotogramas de cámara y los envía al endpoint Django de validación.
2. Django y OpenCV exigen JPEG dentro de límites, un único rostro, posición/tamaño aceptables, iluminación y nitidez; se recorta a 256×256.
3. El servicio Django firma la captura estable y verifica consentimiento.
4. Registro guarda el recorte JPEG en el filesystem y almacena la ruta en `usuario.foto_registro`.
5. Reserva/recojo comparan una captura nueva contra el archivo registrado mediante DeepFace/Facenet512. Vitalidad FasNet ONNX está disponible en módulo local.

No hay almacenamiento en `facial-service/storage/rostros/` porque esa ruta/proceso no existe en el árbol. DeepFace y ONNX son dependencias del backend y pueden requerir pesos del modelo durante la primera ejecución.

## Ejecución y límites

La guía vigente debe usar el entorno ya existente y la raíz del repositorio, ejecutando `python backend/manage.py ...` o activando el entorno y comprobando primero qué intérprete queda activo. La carpeta `.venv/` y una carpeta `env/` existen en el checkout inspeccionado; no crear otra ni asumir que ambas son entornos válidos.

La instancia local MySQL fue comprobada previamente en modo solo lectura: la base `biblioteca_unamba` respondió y se vieron 7 escuelas, 11 libros y 2 usuarios. Esto acredita la conexión y datos disponibles en ese momento; no certifica que todos los listados/pantallas consulten correctamente ni que Docker esté configurado.
