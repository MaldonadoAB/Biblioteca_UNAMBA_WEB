# Informe de auditoría y propuesta de mejoras

**Proyecto:** Biblioteca_UNAMBA_WEB  
**Revisión:** 4 de diciembre de 2026  
**Tipo:** análisis del checkout actual; solo se editaron documentos dentro de `docs/`.

## Resumen ejecutivo

El código actual es una aplicación Django MVT organizada en varias capas funcionales. La conexión local MySQL estaba operativa en la inspección anterior y había filas de escuelas, libros y usuarios. Las plantillas se encuentran separadas de los módulos Python y los estilos/scripts están separados.

La documentación anterior mezclaba varios estados y afirmaba que existían un frontend REST desacoplado, un microservicio facial y Compose de cuatro servicios. No se encontraron esos componentes en el árbol actual: el facial se ejecuta dentro del backend Django y el URLconf incluye tres módulos de rutas. La discrepancia más urgente es el tipo de `usuario.foto_registro`: el modelo espera ruta VARCHAR pero el SQL de referencia declara LONGBLOB.

**Conclusión:** la base funcional está organizada y tiene flujos implementados, pero hay que fijar primero el contrato real de foto/esquema y el origen de datos de cada pantalla antes de ampliar la arquitectura o mover datos.

## Qué está bien

| Área | Observación del código | Valor para mantenimiento |
|---|---|---|
| Organización | La aplicación se encuentra bajo `backend/app/` con modelos, vistas, formularios, servicios, comandos y pruebas. | Permite ubicar responsabilidades sin reconstruir el proyecto. |
| Presentación | Hay 46 plantillas Django en `frontend/templates/`; CSS, JS e imágenes están bajo `frontend/static/`, organizados por área. | Se puede mejorar una pantalla sin mezclar estilos y lógica Python. |
| Rutas | `config/urls.py` delega a archivos `app/urls/{public,estudiante,bibliotecario}.py`. | Las rutas están separadas por ámbito; se puede revisar cada grupo. |
| Negocio | Existen servicios para usuarios, libros, inventario, reservas, préstamos, devoluciones, panel y reportes. | Hay un lugar para coordinar reglas y transacciones. |
| Datos | Hay 11 módulos de modelo y SQL de referencia con 11 tablas de negocio. Se usa ORM y conexión MySQL configurable. | El modelo relacional y los nombres de negocio están explícitos. |
| Seguridad web | Se observan backend de autenticación para `Usuario`, middleware Django, CSRF y decoradores de rol en los flujos. | Se conservan sesiones y controles del framework. Cada endpoint/view debe verificarse por ruta y operación concreta. |
| Operaciones concurrentes | Los servicios de reserva/préstamo usan `transaction.atomic()` y `select_for_update()` en cambios de inventario. | Protege estados de reserva/copia cuando se mantiene la revalidación dentro de transacción. |
| Captura facial | El código limita tamaño/formato/dimensiones, requiere un rostro, evalúa posición, luz y nitidez, firma capturas y recorta a 256×256. | Reglas biométricas están del lado servidor, no solo en JavaScript. |
| Comparación facial | DeepFace/Facenet512 y comprobación FasNet ONNX están encapsulados en módulos facial locales. | Existe un camino de comparación reutilizable para flujos que ya lo llaman. |
| Estado de Django | `python backend/manage.py check` pasó sin incidencias el 4 de diciembre de 2026. | Imports, settings y configuración general de Django cargan en el entorno comprobado. |

## Discrepancias y riesgos por prioridad

### P0 — Foto facial: ORM, SQL y filesystem no coinciden

- `backend/app/models/usuario.py`: `foto_registro` es `CharField(max_length=255)`.
- `database/biblioteca.sql`: `foto_registro` es `LONGBLOB`.
- `backend/config/settings.py`: `ROSTROS_ROOT` apunta a `<raíz>/rostros`.
- `backend/app/reconocimiento_facial/almacenamiento.py`: guarda archivos en ese directorio y retorna una ruta relativa `rostros/...`.
- `backend/app/services/usuario_service.py` guarda esa ruta en el campo.

Por ello el SQL versionado no representa el esquema que el modelo espera para la ruta. Si la BD activa conserva BLOB, el driver/ORM puede fallar al convertir valores JPEG binarios a texto; si una instalación nueva ejecuta el SQL, el campo resultaría BLOB aunque se escriba una ruta. Antes de tocar el registro o comparar rostros, consultar en solo lectura `SHOW CREATE TABLE usuario` y los tipos/valores (conteos, no volcar datos biométricos). Diseñar una migración con copia de seguridad y columna temporal; no cambiar la tabla ni reimportar el SQL durante esta auditoría.

### P0 — Confirmar que las fotos están persistidas en una ubicación privada

El proyecto escribe la foto recortada al filesystem local `rostros/`, no al microservicio facial. Para producción faltan decisiones/documentación verificable sobre permisos del directorio, respaldo, retención, recuperación junto con MySQL y despliegue compartido entre instancias. El formulario tiene caminos para actualizar la foto; confirmar que la sustitución y eliminación del archivo anterior son consistentes con MySQL.

### P1 — Documentación de ejecución tiene instrucciones contradictorias

- README raíz propone copiar `.env.example`, crear otro entorno `env/` e instalar paquetes.
- La revisión encontró tanto `env/` como `.venv/`; el usuario ha indicado previamente que usa `.venv` y que no quiere otro entorno.
- `.env.example` señala MySQL puerto 3306 mientras `settings.py` usa 3307 como valor predeterminado.
- Los documentos previos declaraban Docker y microservicio FastAPI que no están en el árbol actual.

Antes de cambiar código, establecer una sola guía de arranque que indique el intérprete existente, puerto MySQL efectivo, cómo cargar variables y qué URL abrir. No compartir secretos ni copiar valores de `.env` a documentos.

### P1 — Aclarar origen de los datos del catálogo público

Hay rutas y plantillas para catálogo público (`/catalogo/`, detalle y portada) además del catálogo autenticado del estudiante. La conexión MySQL estuvo disponible en la lectura anterior (7 escuelas, 11 libros y 2 usuarios), pero eso no prueba por sí solo que todos los views consulten el mismo host/base o que el catálogo público aplique sus filtros correctamente. La siguiente depuración debe seguir: ruta URL → vista → servicio/queryset → template/contexto → respuesta HTML. Comenzar con GET y conteos SQL de solo lectura; no insertar registros ficticios.

### P1 — Rutas temporales para panel bibliotecario

`app/urls/bibliotecario.py` contiene dos rutas bajo `desarrollo/`; vistas/servicios/comando relacionado habilitan acceso temporal según configuración local. Revisar condiciones de `DEBUG`, IP, proxy, host, CSRF, expiración y si se crea un usuario técnico. No presentar este flujo como autenticación real. Antes de exponer el sitio fuera de localhost, verificar que no sea alcanzable desde red y retirar el bypass solo después de revisar referencias, pruebas y cuentas existentes.

### P2 — Separación REST y microservicio facial no implementados

El frontend son plantillas Django renderizadas por el backend. JavaScript atiende cámara e interacciones; los POST van a vistas Django. Las rutas son MVT y no se encontró DRF, OpenAPI, cliente HTTP facial o FastAPI. Si la meta sigue siendo frontend independiente + servicio facial, dividir el trabajo por pantalla/contrato y conservar primero el flujo actual comprobado. No documentar un contrato API antes de implementar y probar sus respuestas y permisos.

### P2 — Docker no está preparado en el checkout actual

No existe `docker-compose.yml` ni Dockerfile visible. `database/biblioteca.sql` es un script de creación de esquema (11 tablas y sin `INSERT`), así que una instalación limpia iniciada con él no tendrá escuelas/libros/usuarios precargados. Añadir MySQL Docker cambiaría el origen de datos del proyecto local; debe ser opcional y aislado, con volumen separado y una política explícita de carga de datos. Nunca borrar volúmenes para “reiniciar” sin confirmar qué contienen.

### P2 — Tests e integración con base real

Se encontraron cinco módulos de pruebas. Antes de ejecutar una suite completa, inspeccionar sus clases y `DATABASES['default']['TEST']`; una prueba con `TestCase` puede intentar crear una base test en el servidor MySQL configurado. Las pruebas `SimpleTestCase` y dobles pueden correrse sin escribir, pero confírmalo en el código. Hacer luego pruebas de integración en DB desechable, no sobre la base con los datos existentes.

## Evidencia de esta revisión

- `python backend/manage.py check`: PASS, `System check identified no issues (0 silenced)`.
- Inventario: 11 módulos de modelos, 46 templates, 8 CSS, 8 JS y 5 módulos de tests.
- Estructura: `config/urls.py` incluye tres archivos de rutas de la app.
- Dependencias: requirements backend contiene Django, mysqlclient, DeepFace, ONNX Runtime, NumPy, OpenCV y python-dotenv; no se vieron FastAPI, DRF ni `requests` como cliente facial separado.
- Compose/FastAPI: no encontrados en la raíz/directorio de servicio; `facial-service/main.py` no existe.
- MySQL: la lectura de solo lectura realizada previamente en esta conversación confirmó que `biblioteca_unamba` respondía en `DESKTOP-PM6LTPA:3307`, con 7 escuelas, 11 libros y 2 usuarios. No se emitieron filas personales ni se escribió nada.
- Pruebas completas, operación de registro facial real y build Docker: no ejecutados durante esta auditoría.
- Git: antes de editar documentación, el único estado pendiente visible era `backend.zip` sin seguimiento; no se modificó ni se eliminó.

## Orden recomendado para las mejoras posteriores

### Fase 1 — Confirmar datos y resolver la carga visible

1. Repetir `python backend/manage.py check` con el intérprete correcto.
2. Capturar errores exactos del navegador y log de Django durante `/catalogo/` y `/catalogo/<id>/`.
3. Consultar en solo lectura `SELECT DATABASE(), @@hostname, @@port`, conteos de tablas relevantes y `SHOW CREATE TABLE usuario`.
4. Seguir cada ruta pública a su vista, servicio, queryset y contexto de template; comprobar que los libros activos y portadas se devuelvan como espera HTML.
5. No usar `migrate`, `flush`, el SQL completo ni altas de prueba contra la base de datos existente.

### Fase 2 — Formalizar datos faciales sin pérdida

1. Comparar esquema real de las 11 tablas con ORM y `database/biblioteca.sql`.
2. Acordar si las fotos nuevas viven en filesystem con rutas o BLOB; el código actual ya guarda archivo + ruta, pero el SQL no refleja esa decisión.
3. Preparar backup verificado, inventario de registros BLOB/rutas, migración reversible y reconciliación de archivos.
4. Probar en copia aislada y comparar registro, login, actualización foto, reserva/recojo antes de aplicar a datos existentes.

### Fase 3 — Seguridad y operación local

1. Consolidar instrucciones de `.venv`, `.env` y puerto DB sin crear entornos ni sobrescribir el actual.
2. Revisar acceso de desarrollo a bibliotecario y establecer cómo autentica el bibliotecario real.
3. Definir permisos, backup y recuperación del directorio privado `rostros/`.

### Fase 4 — Arquitectura futura, si se confirma como objetivo

1. Mantener Django monolítico con capas actuales como punto de partida.
2. Diseñar contratos API versionados para una pantalla a la vez, incluyendo CSRF/sesión o estrategia auth, permisos, errores y paginación.
3. Migrar templates sin alterar sus diseños; comparar rutas, formularios, filtros y navegaciones.
4. Separar facial en un único servicio solo después de precisar despliegue y almacenamiento compartido/volumen. No mover inferencia sin resolver persistencia de la ruta.
5. Preparar Docker al final con MySQL aislado y persistente, secrets fuera de Git, healthchecks, build probado e instrucciones para no confundir DB local y contenedor.

## Condiciones antes de iniciar una modificación

- Tener identificado qué URL se usa y el error exacto.
- Tener comprobado a qué host/puerto/base conecta Django, sin divulgar contraseña.
- Saber si `foto_registro` guarda BLOB o ruta en la instancia activa.
- Confirmar backup antes de cualquier cambio de esquema/archivo o importación.
- Acordar si se conserva MVT o si se va a hacer una transición pantalla por pantalla a REST.
