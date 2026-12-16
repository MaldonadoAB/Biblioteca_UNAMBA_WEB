# Arquitectura de Biblioteca Inteligente UNAMBA

Esta guía explica la estructura y el funcionamiento de la implementación actual. Sus diagramas y tablas sirven como material de consulta y de estudio del código.

[Documento principal](../README.md) · [Mapa de archivos](MAPA_DE_ARCHIVOS.md) · [Fuentes de los diagramas](diagramas/)

## 1. Enfoque arquitectónico

| Concepto | Aplicación en el proyecto |
|---|---|
| Monolito | La funcionalidad web y el motor facial forman parte de una aplicación Django que se ejecuta como una unidad. |
| MVT | Los modelos representan datos; las vistas atienden solicitudes; las plantillas generan las páginas. |
| Capas de responsabilidad | Configuración, seguridad, vistas, formularios, servicios, modelos y reconocimiento facial separan tareas. |
| Organización por dominio | Los servicios se agrupan en usuarios, libros, reservas, préstamos, inventario y reportes. |
| Separación física | Python vive en `backend/`; plantillas y recursos de presentación viven en `frontend/`. |
| Una aplicación Django de negocio | `app/` reúne los dominios y se registra mediante `apps.py`. Los dominios no son aplicaciones Django independientes. |

Las capas son una organización lógica. El proyecto permite consultas ORM desde ciertas vistas y formularios; no impone que todo acceso a datos pase exclusivamente por un servicio.

La carpeta `frontend/` contiene plantillas dependientes de Django y recursos que se ejecutan en el navegador. Su separación física no constituye un segundo servidor de aplicación.

## 2. Vistas C4

C4 permite describir el sistema con distintos niveles de detalle. Se utiliza la misma implementación en las cuatro vistas: contexto, contenedores, componentes y código.

Las imágenes SVG pueden visualizarse directamente en Markdown. Sus fuentes Mermaid `.mmd` usan diagramas de flujo para expresar los elementos y relaciones de cada nivel C4.

### C4 — Nivel 1: contexto

![Contexto C4: visitante, estudiante y bibliotecario utilizan la biblioteca](diagramas/c4_contexto.svg)

[Fuente editable](diagramas/c4_contexto.mmd)

| Actor | Relación con el sistema |
|---|---|
| Visitante | Consulta el catálogo y las recomendaciones públicas. |
| Estudiante | Registra su cuenta, reserva, consulta sus operaciones y administra su perfil. |
| Bibliotecario | Mantiene la colección y atiende reservas, préstamos y devoluciones. |

En este nivel, la biblioteca se representa como un solo sistema. Los detalles de Python, MySQL y los módulos internos se muestran en los niveles siguientes.

### C4 — Nivel 2: contenedores

![Contenedores C4: navegador, Django, MySQL, fotografías y recursos faciales](diagramas/c4_contenedores.svg)

[Fuente editable](diagramas/c4_contenedores.mmd)

| Elemento | Responsabilidad y tecnología |
|---|---|
| Navegador | Presenta HTML y CSS, ejecuta JavaScript y obtiene capturas de cámara con autorización del usuario. |
| Aplicación Django | Renderiza páginas, recibe formularios y solicitudes JSON, aplica reglas y ejecuta el procesamiento facial. |
| MySQL | Conserva los datos de negocio y las sesiones de Django, según el esquema de la instalación. |
| `rostros/` | Almacena las fotografías privadas a través del módulo de almacenamiento facial. |
| `env/` | Contiene recursos locales utilizados por los modelos faciales. |

«Contenedor» tiene aquí el significado de C4: aplicación o almacén de datos. No implica Docker. `rostros/` y `env/` son recursos de archivos, no procesos adicionales. OpenCV, DeepFace y ONNX Runtime se utilizan dentro del proceso Python.

### C4 — Nivel 3: componentes

![Componentes C4: configuración, seguridad, vistas, formularios, servicios, modelos y motor facial](diagramas/c4_componentes.svg)

[Fuente editable](diagramas/c4_componentes.mmd)

La entrada web pasa por la configuración y los controles de acceso. Las vistas coordinan formularios, servicios y presentación; los servicios utilizan los modelos y el subsistema facial cuando el caso de uso lo requiere.

Las flechas muestran las relaciones principales. También existen colaboraciones específicas, como un formulario que consulta el ORM o prepara una portada mediante un servicio.

### C4 — Nivel 4: código de una reserva

![Código C4: funciones y entidades que intervienen al confirmar una reserva](diagramas/c4_codigo_reserva.svg)

[Fuente editable](diagramas/c4_codigo_reserva.mmd)

La vista `confirmar_reserva()` entrega el certificado al servicio `confirmar_reserva_estudiante()`. El servicio comprueba la firma, bloquea los registros necesarios, revalida las restricciones y crea la reserva junto con su evidencia de validación. Actualiza el ejemplar, registra el movimiento de inventario y consume la prueba utilizada.

El diagrama selecciona un caso de uso para mostrar el nivel de código; no intenta representar cada función del proyecto. La comparación facial ocurre en la fase previa de verificación.

## 3. Capas de implementación

### 3.1 Configuración y entrada — `backend/config/`

| Archivo | Qué contiene |
|---|---|
| `settings.py` | Aplicaciones instaladas, middleware, plantillas, recursos estáticos, conexión MySQL y sesiones. |
| `urls.py` | Las rutas públicas, de acceso, de estudiante y de bibliotecario, además del administrador Django. |
| `asgi.py` y `wsgi.py` | Puntos de entrada de la aplicación para servidores compatibles con Django. |
| `__init__.py` | Identificación del paquete Python. |

`backend/manage.py` permite utilizar las herramientas estándar de Django, como comprobar la configuración, iniciar el servidor local o abrir una consola. `backend/requirements.txt` declara las dependencias.

### 3.2 Aplicación y seguridad — `backend/app/`

`apps.py` registra la aplicación. Su inicialización mantiene el tratamiento de `last_login` del usuario estándar de Django, sin añadir ese campo a la tabla de usuarios de negocio.

`seguridad.py` concentra:

- `UsuarioBackend`: autenticación de los usuarios de la biblioteca mediante correo y contraseña.
- `usuario_required` y `bibliotecario_required`: acceso con una cuenta activa y el rol correspondiente.
- `exigir_bibliotecario`: comprobación del operador dentro de servicios.
- `es_local`: restricciones de la entrada de desarrollo.
- `compatibilizar_sesiones`: adaptación de la referencia anterior del backend en sesiones existentes.
- `id_filtro_valido`: comprobación de identificadores recibidos en filtros.

La compatibilidad de sesiones se ejecuta después del middleware de sesiones y antes del middleware de autenticación. El backend estándar de Django permanece disponible para el administrador.

### 3.3 Vistas — `app/views/`

Las vistas reciben `request`, leen los parámetros, aplican decoradores, coordinan el caso de uso y construyen una respuesta HTML, JSON, una imagen o un archivo CSV.

| Archivo | Área que atiende |
|---|---|
| [inicio.py](../backend/app/views/inicio.py) | Inicio, catálogo público, detalle y portadas públicas. |
| [usuario.py](../backend/app/views/usuario.py) | Inicio y cierre de sesión, registro y acceso de desarrollo. |
| [estudiante.py](../backend/app/views/estudiante.py) | Cuenta, catálogo, reservas, préstamos, historial y perfil del estudiante. |
| [bibliotecario.py](../backend/app/views/bibliotecario.py) | Gestión de colección, inventario, operaciones, estudiantes, recomendaciones y reportes. |
| [reconocimiento_facial.py](../backend/app/views/reconocimiento_facial.py) | Validación de fotogramas y prueba facial de identidad. |

El contexto es el conjunto de datos que una vista entrega a su plantilla. Incluye formularios, páginas de resultados, filtros, títulos, avisos y registros necesarios para la pantalla.

### 3.4 Formularios — `app/forms/`

Un formulario define los campos esperados, convierte los valores recibidos y expresa los errores de validación. Un `ModelForm` también se relaciona con la estructura de un modelo.

| Archivo | Formularios y finalidad |
|---|---|
| `usuario_form.py` | Acceso, registro, contraseña y actualización de fotografía. |
| `libro_form.py` | Datos del libro, portada y asociación con escuelas. |
| `categoria_form.py` | Datos de categorías. |
| `ejemplar_form.py` | Alta de ejemplares y edición de ubicación o estado. |
| `reserva_form.py` | Datos de una reserva registrada por el bibliotecario. |
| `prestamo_form.py` | Datos del préstamo durante el recojo y conversión de fecha local. |
| `devolucion_form.py` | Condición y observación al devolver un préstamo. |
| `historial_form.py` | Filtros del historial del estudiante. |
| `reporte_form.py` | Periodos de consulta para reportes. |
| `panel_form.py` | Presentación común de campos y selección del estado de un usuario. |

Los formularios y servicios se complementan. Un formulario valida la entrada de una solicitud; un servicio vuelve a comprobar las reglas que deben cumplirse al ejecutar una operación, incluso si se invoca desde otra entrada.

### 3.5 Servicios — `app/services/`

Los servicios concentran operaciones y consultas relacionadas con cada dominio. En las operaciones que modifican inventario se emplean transacciones y bloqueos cuando el código lo requiere.

| Servicio | Qué hace | Colaboraciones principales |
|---|---|---|
| [usuarios.py](../backend/app/services/usuarios.py) | Registro, consultas del estudiante, avisos, historial, contraseña, fotografía y enlaces locales de desarrollo. | Usuario, escuela, consultas de reservas y préstamos, almacenamiento y validación facial. |
| [libros.py](../backend/app/services/libros.py) | Catálogo, libros, categorías, preparación de portadas y recomendaciones. | Libro, categoría, escuelas, ejemplares e inventario. |
| [reservas.py](../backend/app/services/reservas.py) | Restricciones, verificación de identidad, certificados, confirmación, cierre y vencimientos. | Usuario, ejemplar, reserva, sesión, validación facial e inventario. |
| [prestamos.py](../backend/app/services/prestamos.py) | Verificación de recojo, registro de préstamo, devolución y vencimientos. | Reserva, préstamo, devolución, usuario, ejemplar y motor facial. |
| [inventario.py](../backend/app/services/inventario.py) | Altas y edición de ejemplares, consultas y registro de movimientos. | Libro, ejemplar y movimiento de inventario. |
| [reportes.py](../backend/app/services/reportes.py) | Indicadores, resumen de biblioteca y agrupaciones por periodo. | Consultas y agregaciones ORM de reservas, préstamos, devoluciones y stock. |

Algunas consultas utilizadas por `usuarios.py` se importan dentro de sus funciones para evitar dependencias circulares entre servicios.

### 3.6 Modelos — `app/models/`

Los modelos describen las entidades, relaciones y restricciones del dominio. El ORM transforma consultas Python en operaciones SQL.

| Modelo | Representa |
|---|---|
| `Categoria` | Clasificación temática de libros. |
| `EscuelaProfesional` | Escuelas asociadas a estudiantes y libros. |
| `Usuario` | Cuenta de la biblioteca, rol, estado y referencia de fotografía. |
| `Libro` | Información bibliográfica y portada. |
| `LibroEscuelaProfesional` | Asociación de libros con escuelas. |
| `LibroRecomendado` | Selección y orden de libros publicados como recomendación. |
| `Ejemplar` | Copia física de un libro, código, ubicación y estado. |
| `Reserva` | Solicitud de un usuario sobre un ejemplar y su plazo de recojo. |
| `Prestamo` | Entrega de un ejemplar a partir de una reserva atendida. |
| `Devolucion` | Recepción de un préstamo y condición del ejemplar. |
| `MovimientoInventario` | Registro de cambios realizados sobre un ejemplar. |
| `ValidacionFacial` | Evidencia de una validación, con resultado y datos de comparación. |

Una categoría agrupa libros y un libro tiene ejemplares. Un estudiante reserva un ejemplar; una reserva puede originar un préstamo y este una devolución. Los movimientos registran los cambios del ejemplar, mientras la validación facial conserva la evidencia de identidad vinculada a la operación correspondiente.

Los 12 modelos de negocio declaran `managed = False`: representan tablas existentes que Django no administra mediante migraciones de esos modelos. Las sesiones y el administrador utilizan además componentes propios de Django. El SQL de `database/` es una referencia y debe distinguirse del esquema real de cada instalación.

### 3.7 Reconocimiento facial — `app/reconocimiento_facial/`

| Archivo | Responsabilidad |
|---|---|
| `deteccion_rostro.py` | Decodificar JPEG, detectar rostros y comprobar dimensiones, posición y calidad; preparar el recorte. |
| `comparacion_rostros.py` | Preparar imágenes y comparar una fotografía registrada con una captura mediante DeepFace. |
| `deteccion_suplantacion.py` | Comprobar vitalidad mediante FasNet y el motor ONNX disponible. |
| `validacion_captura.py` | Evaluar estabilidad, emitir y comprobar certificados de captura, y verificar identidad. |
| `almacenamiento_fotos.py` | Guardar, leer, reemplazar o eliminar fotografías dentro del directorio privado. |

El modelo de comparación es `Facenet512`; el código utiliza detección OpenCV y distancia coseno. NumPy representa las imágenes y ONNX Runtime ejecuta la parte de vitalidad. Estos componentes son bibliotecas del backend.

La fotografía privada se guarda en `rostros/`; `Usuario.foto_registro` conserva su referencia. `env/` contiene recursos locales de los modelos y `.venv/` es el entorno Python: son carpetas con responsabilidades distintas.

## 4. Presentación — `frontend/`

| Carpeta | Contenido |
|---|---|
| `templates/` | Plantillas Django, con una base y páginas de cada área. |
| `static/css/` | Estilos generales, públicos, de usuario, estudiante, bibliotecario y reconocimiento facial. |
| `static/js/` | Interacciones públicas, acceso, estudiante, bibliotecario, reservas y captura facial. |
| `static/img/` | Identidad institucional, campus, fondos y portadas estáticas. |

La plantilla `base.html` organiza el documento HTML y la navegación correspondiente. Algunas páginas agrupan listado, detalle y formulario; la ruta resuelta permite elegir la variante que se muestra. Esto no convierte distintas pantallas en una aplicación de una sola página.

Las etiquetas `url` y `static` resuelven direcciones. Los formularios incluyen protección CSRF. JavaScript registra eventos y envía solicitudes a las vistas Django mediante `fetch` cuando se necesita interacción sin recargar toda la página.

## 5. Flujos del sistema

### Solicitud web habitual

1. El navegador solicita una dirección.
2. Django aplica los middleware y resuelve la ruta.
3. La vista verifica el acceso y prepara el caso de uso.
4. El formulario valida los datos cuando corresponde.
5. El servicio realiza consultas o coordina una operación.
6. Los modelos acceden a MySQL.
7. La vista devuelve una plantilla renderizada u otro tipo de respuesta.
8. El navegador presenta el resultado; JavaScript atiende las interacciones siguientes.

### Registro y fotografía

La captura requiere consentimiento y pasa por comprobaciones de imagen y estabilidad. El backend valida la captura recibida y los datos del estudiante, guarda la fotografía privada y crea la cuenta con la contraseña procesada por los mecanismos de Django.

### Reserva del estudiante

La reserva tiene dos fases. Primero se valida una captura y se compara con la fotografía registrada; la verificación genera un certificado temporal asociado al usuario, libro y sesión. Después, la confirmación comprueba ese certificado y vuelve a revisar disponibilidad y restricciones dentro de una transacción.

La confirmación utiliza bloqueos sobre los registros necesarios, crea la reserva y su evidencia facial, cambia el estado del ejemplar y registra el movimiento. La prueba utilizada se consume para impedir su reutilización.

### Recojo y préstamo

El bibliotecario atiende una reserva. El estudiante proporciona una nueva captura, el servicio comprueba la identidad y la operación revalida el estado de la reserva, del ejemplar y del usuario antes de registrar el préstamo. La comparación precede a los bloqueos de la operación transaccional.

### Devolución e inventario

La devolución recibe la condición y observación del ejemplar, verifica que el préstamo pueda devolverse y registra la operación. El préstamo queda devuelto y el ejemplar pasa al estado que corresponde a su condición, junto con un movimiento de inventario.

### Sincronización de vencimientos

El JavaScript del estudiante utiliza el POST `/mi-cuenta/actualizar-vencimientos/`. Ese flujo sincroniza sus préstamos y hasta 30 reservas por petición. Los POST bibliotecarios de nueva reserva y confirmación de recojo ejecutan la sincronización global con un operador autorizado.

Las reservas vencidas se cierran mediante el servicio que registra el movimiento de inventario; los préstamos activos que superaron su fecha cambian a vencidos. Esta sincronización depende de los flujos indicados y no es una tarea programada en segundo plano.

## 6. Decisiones de implementación

| Decisión | Consecuencia |
|---|---|
| Un solo proceso de aplicación | Las áreas comparten configuración, sesiones y reglas dentro de Django. |
| Servicios por dominio | Las operaciones relacionadas se localizan en un módulo reconocible. |
| Validación en formularios y servicios | Se separan los errores de entrada de las condiciones necesarias para operar. |
| ORM y transacciones | Las consultas usan modelos y las operaciones críticas protegen estados concurrentes. |
| Fotografía en almacenamiento privado | El archivo se gestiona mediante su módulo y la cuenta conserva una referencia. |
| Verificación facial en el servidor | Las comprobaciones de identidad no dependen exclusivamente del JavaScript del navegador. |
| Plantillas renderizadas por Django | Las vistas, los contextos y la navegación permanecen integrados con el backend. |

## 7. Cómo estudiar el código

1. Lee `config/urls.py` y elige una ruta.
2. Abre la función asociada en `views/` y localiza sus decoradores.
3. Identifica el formulario y el servicio utilizados.
4. Sigue las reglas del servicio y los modelos que consulta.
5. Revisa la plantilla, sus recursos CSS y los eventos JavaScript.
6. Si interviene identidad facial, sigue la captura y la comparación en `reconocimiento_facial/`.

Como primer caso completo, puede seguirse `est_confirmar_reserva` y relacionarlo con el diagrama C4 de nivel 4.
