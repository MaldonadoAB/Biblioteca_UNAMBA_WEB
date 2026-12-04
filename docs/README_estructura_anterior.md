# Biblioteca UNAMBA

Proyecto monolítico Django MVT: una aplicación `app`, MySQL existente y un solo
archivo de rutas, `config/urls.py`. Conserva las interfaces públicas, el registro,
el login y la captura facial existentes. Incluye un panel de bibliotecario con
gestión de libros, ejemplares, reservas, préstamos, devoluciones y reportes.

## Ejecutar con el entorno existente

Desde la raíz del proyecto, en PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py runserver
```

La conexión MySQL permanece directamente en `config/settings.py`. Se pueden
editar allí `NAME`, `USER`, `PASSWORD`, `HOST` y `PORT`. No se utilizan archivos
`.env`, otra conexión, otra base de datos ni otro entorno virtual.
Las dependencias existentes están en `requirements.txt`; no se agregaron paquetes.

## Estructura actual

```text
Biblioteca_UNAMBA_WEB/
|-- config/
|   |-- __init__.py
|   |-- asgi.py
|   |-- settings.py
|   |-- urls.py
|   `-- wsgi.py
|-- app/
|   |-- backend/
|   |   |-- reconocimiento_facial/
|   |   |   |-- __init__.py
|   |   |   |-- deteccion.py
|   |   |   |-- verificacion.py
|   |   |   `-- vitalidad.py
|   |   `-- __init__.py
|   |-- forms/
|   |   |-- __init__.py
|   |   |-- categoria_form.py
|   |   |-- devolucion_form.py
|   |   |-- ejemplar_form.py
|   |   |-- historial_form.py
|   |   |-- libro_form.py
|   |   |-- panel_form.py
|   |   |-- prestamo_form.py
|   |   |-- reporte_form.py
|   |   |-- reserva_form.py
|   |   `-- usuario_form.py
|   |-- management/
|   |   |-- commands/
|   |   |   |-- __init__.py
|   |   |   |-- sesion_bibliotecario.py
|   |   |   `-- sincronizar_biblioteca.py
|   |   `-- __init__.py
|   |-- migrations/
|   |   `-- __init__.py
|   |-- models/
|   |   |-- __init__.py
|   |   |-- categoria.py
|   |   |-- devolucion.py
|   |   |-- ejemplar.py
|   |   |-- escuela_profesional.py
|   |   |-- libro.py
|   |   |-- libro_escuela_profesional.py
|   |   |-- movimiento_inventario.py
|   |   |-- prestamo.py
|   |   |-- reserva.py
|   |   |-- usuario.py
|   |   `-- validacion_facial.py
|   |-- services/
|   |   |-- __init__.py
|   |   |-- categoria_service.py
|   |   |-- desarrollo_service.py
|   |   |-- devolucion_service.py
|   |   |-- estudiante_service.py
|   |   |-- facial_service.py
|   |   |-- imagen_service.py
|   |   |-- inventario_service.py
|   |   |-- libro_service.py
|   |   |-- panel_service.py
|   |   |-- prestamo_service.py
|   |   |-- reserva_service.py
|   |   `-- usuario_service.py
|   |-- static/
|   |   |-- css/
|   |   |   |-- base.css
|   |   |   |-- bibliotecario.css
|   |   |   |-- estudiante.css
|   |   |   |-- facial.css
|   |   |   |-- inicio.css
|   |   |   `-- usuario.css
|   |   |-- img/
|   |   |   `-- logo_unamba.jpg
|   |   `-- js/
|   |       |-- bibliotecario.js
|   |       |-- facial.js
|   |       |-- libros.js
|   |       |-- prestamos.js
|   |       |-- reservas.js
|   |       `-- usuario.js
|   |-- templates/
|   |   |-- bibliotecario/
|   |   |   |-- partials/
|   |   |   |   |-- barras_periodo.html
|   |   |   |   |-- campos.html
|   |   |   |   |-- filtros_estado.html
|   |   |   |   |-- paginacion.html
|   |   |   |   |-- tabla_ejemplares.html
|   |   |   |   |-- tabla_prestamos.html
|   |   |   |   `-- tabla_reservas.html
|   |   |   |-- acceso_desarrollo.html
|   |   |   |-- base.html
|   |   |   |-- categorias.html
|   |   |   |-- detalle_libro.html
|   |   |   |-- detalle_usuario.html
|   |   |   |-- devoluciones.html
|   |   |   |-- ejemplares.html
|   |   |   |-- formulario.html
|   |   |   |-- inventario.html
|   |   |   |-- libros.html
|   |   |   |-- panel.html
|   |   |   |-- prestamos.html
|   |   |   |-- recojo.html
|   |   |   |-- reportes.html
|   |   |   |-- reservas.html
|   |   |   `-- usuarios.html
|   |   |-- estudiante/
|   |   |   |-- partials/
|   |   |   |   `-- paginacion.html
|   |   |   |-- base.html
|   |   |   |-- catalogo.html
|   |   |   |-- detalle_libro.html
|   |   |   |-- detalle_reserva.html
|   |   |   |-- historial.html
|   |   |   |-- panel.html
|   |   |   |-- perfil.html
|   |   |   |-- prestamos.html
|   |   |   |-- reservar.html
|   |   |   `-- reservas.html
|   |   |-- partials/
|   |   |   |-- captura_facial.html
|   |   |   |-- marca_institucional.html
|   |   |   |-- mensajes.html
|   |   |   |-- navbar.html
|   |   |   |-- sidebar.html
|   |   |   `-- tarjeta_libro.html
|   |   |-- usuario/
|   |   |   |-- login.html
|   |   |   `-- registro.html
|   |   |-- base.html
|   |   `-- inicio.html
|   |-- tests/
|   |   |-- __init__.py
|   |   |-- test_bibliotecario.py
|   |   |-- test_estudiante.py
|   |   |-- test_facial.py
|   |   |-- test_panel_integracion.py
|   |   `-- test_usuario.py
|   |-- views/
|   |   |-- __init__.py
|   |   |-- bibliotecario_view.py
|   |   |-- categoria_view.py
|   |   |-- devolucion_view.py
|   |   |-- ejemplar_view.py
|   |   |-- estudiante_view.py
|   |   |-- facial_view.py
|   |   |-- inicio_view.py
|   |   |-- inventario_view.py
|   |   |-- libro_view.py
|   |   |-- panel_comun.py
|   |   |-- prestamo_view.py
|   |   |-- reporte_view.py
|   |   |-- reserva_view.py
|   |   |-- usuario_bibliotecario_view.py
|   |   `-- usuario_view.py
|   |-- __init__.py
|   |-- admin.py
|   |-- apps.py
|   |-- backends.py
|   |-- decorators.py
|   `-- reconocimiento_facial.py
|-- manage.py
|-- biblioteca.sql
|-- requirements.txt
|-- .gitignore
`-- README.md
```

Solo se crean archivos para funcionalidades implementadas. Los paneles del estudiante
y del bibliotecario usan layouts independientes y comparten los datos de MySQL.

## Responsabilidades

- **Modelos:** los 11 modelos se conservaron sin cambios, con `managed=False`,
  sus columnas, claves y relaciones. Se utiliza directamente el ORM, sin
  repositorios. `usuario.foto_registro` sigue siendo el LONGBLOB existente.
- **Vistas:** `usuario_view.py` reúne registro, login y logout; `inicio_view.py`
  atiende la página pública; `estudiante_view.py` el destino autenticado;
  `facial_view.py` convierte solicitudes y resultados en respuestas JSON.
- **Formularios:** `usuario_form.py` valida campos y carga escuelas activas desde
  MySQL. El servicio aplica las reglas de negocio antes de guardar; no se vuelve
  a calcular en el formulario un usuario que después se descartaría.
- **Servicio de usuarios:** conserva código de seis dígitos, correo
  `[codigo]@unamba.edu.pe`, duplicados, escuela activa, validadores de contraseña
  de Django y asignación exclusiva de `ESTUDIANTE` y `ACTIVO`. Guarda usuario,
  hash y fotografía en la misma transacción.
- **Detección:** `backend/reconocimiento_facial/deteccion.py` decodifica y limita
  imágenes, detecta con OpenCV y comprueba un rostro centrado, iluminado y nítido.
  También vuelve a codificar el JPEG que se entrega al modelo.
- **Verificación:** `verificacion.py` compara dos fotografías mediante DeepFace,
  Facenet512 y distancia coseno. La caché sigue en `.venv/.deepface/weights/`;
  el entorno usa ONNX, sin necesitar TensorFlow.
- **Servicio facial:** `facial_service.py` gestiona los dos segundos estables,
  cinco muestras mínimas, consentimiento, firmas y vencimiento. Coordina la
  demo 1:1 con la foto de la cuenta actual y su bloqueo de concurrencia, sin
  escribir reservas ni validaciones en MySQL.
- **Autenticación:** se conservan `backends.py`, `decorators.py` y `apps.py`.
  Se utilizan autenticación, sesiones y CSRF de Django; `usuario` sigue separado
  del `auth.User` del admin. El cierre exige POST.

## Plantillas y estáticos

Las páginas heredan del documento `base.html`. Los parciales comparten marca,
navegación, mensajes, tarjetas y cámara sin repetir HTML. `base.css` centraliza
reglas comunes y conserva por página los valores originales de color y tipografía.

`usuario.css` reúne login y registro; `estudiante.css` contiene el nuevo panel y
conserva los estilos de la demo anterior. `facial.js` contiene toda la cámara: `getUserMedia`,
guía fija, cuadro del rostro, captura, previsualización, repetición y liberación.
`reservas.js` coordina la demo y el nuevo flujo de reserva, reutilizando la cámara.
`usuario.js` comparte validación del navegador y visibilidad de la contraseña.

La cámara requiere HTTPS o `http://localhost`. La captura se reinicia si pierde
calidad, estabilidad o continuidad. El servidor vuelve a validar la fotografía
al registrar y al probar la reserva. La foto nueva de la demo no se guarda.
Los controles de calidad y estabilidad del registro no son protección antisuplantación.
La reserva del estudiante añade detección de vida pasiva con MiniFASNet, descrita abajo.

Se conservaron las referencias a `biblioteca-fondo.jpg` y `FAC-INGENIERIA.jpg`,
que ya faltaban en `app/static/img/`. El logo existente se conservó sin cambios.

## Rutas conservadas

| Ruta | Nombre |
| --- | --- |
| `/` | `inicio` |
| `/login/` | `login` |
| `/registro/` | `registro` |
| `/registro/validar-rostro/` | `validar_rostro` |
| `/logout/` | `logout` |
| `/mi-cuenta/` | `mi_cuenta` |
| `/mi-cuenta/probar-reserva/` | `probar_reserva` |
| `/admin/` | Admin estándar de Django |

Las rutas nuevas del bibliotecario se describen más abajo. El script de escritorio
conserva los comandos R/V/Q y utiliza los mismos módulos faciales. Solo abre la
cámara al ejecutarlo:

```powershell
python -m app.reconocimiento_facial
```

También admite `python app/reconocimiento_facial.py`. Sus fotografías locales
no se movieron ni eliminaron.

## Archivos retirados después de trasladar su código

- `conexion.py`: diagnóstico del ORM sin dependientes en la aplicación.
- `modelos_mysql.py`: duplicado sin utilizar de los modelos de `app/models/`.
- `app/forms.py`: trasladado a `app/forms/usuario_form.py`.
- `app/tests.py` y `app/test_facial.py`: trasladados a `app/tests/`.
- `app/views/inicio_views.py`, `login_views.py`, `registro_views.py` y
  `facial_views.py`: reemplazados por las vistas organizadas por funcionalidad.
- `app/services/reconocimiento_facial.py`: dividido entre detección, verificación
  y servicio de captura.
- Templates `login_biblioteca_unamba.html` y `registro.html` de la raíz de
  `templates/`: trasladados a `usuario/` y adaptados a herencia.
- CSS `login.css`, `registro.css`, `camara_facial.css` y `reserva_prueba.css`:
  consolidados o renombrados en los archivos actuales.
- JavaScript `login.js`, `registro.js`, `camara_facial.js` y `reserva_prueba.js`:
  consolidados o renombrados en `usuario.js`, `facial.js` y `reservas.js`.
- `scriipt.sql`: renombrado a `biblioteca.sql`, sin cambiar su contenido ni ejecutarlo.

## Verificación sin modificar datos reales

```powershell
python manage.py check
python manage.py test app --verbosity 2
```

Las pruebas están en `app/tests/` y cubren los flujos originales y ambos paneles. Usan
`SimpleTestCase`, dobles del ORM y sesiones en
caché solo dentro de las pruebas. No crean otra base, no utilizan SQLite,
no ejecutan migraciones y no escriben datos en MySQL. La prueba integrada de
registro pasa una foto firmada por el procesamiento real hasta el JPEG asignado
a `foto_registro`, sustituye el detector y el guardado del ORM, y comprueba el
login con las credenciales resultantes.

La comprobación complementaria lee MySQL para escuelas y esquema. Se comparan
huellas de las definiciones y filas de las 11 tablas antes y después. Las páginas
se comparan visualmente en escritorio y móvil; la captura y la demo se prueban
con cámara simulada e identidad solo en memoria, sin crear estudiantes o reservas.
Los archivos temporales de comprobación se eliminan al terminar.

Resultado de la refactorización anterior: `manage.py check` sin incidencias y **50 pruebas
aprobadas**. Las ocho comparaciones visuales (inicio, login, registro y panel;
1440 y 390 píxeles de ancho) conservaron el diseño. La prueba con Edge y cámara
simulada comprobó selección de escuelas, consentimiento, cuadro del rostro,
captura, repetición, interfaz de login y demo facial, sin errores JavaScript
ni archivos CSS/JS ausentes. DeepFace aceptó dos versiones de la misma foto y
rechazó una persona distinta. Las definiciones y las huellas de todas las filas
de las 11 tablas de negocio fueron idénticas antes y después; también lo fueron
`config/settings.py`, los modelos, la autenticación, el logo y el contenido SQL.

## Panel del bibliotecario

Todas sus rutas están bajo `/bibliotecario/` y exigen una cuenta activa con rol
`BIBLIOTECARIO`. Se conserva CSRF en todas las operaciones. Las consultas y los
indicadores utilizan el ORM con la conexión MySQL original; no hay datos de muestra
guardados ni contraseñas o fotografías de estudiantes en los listados.

| Módulo | Funcionalidades |
| --- | --- |
| Inicio | Seis indicadores, préstamos mensuales, disponibilidad y movimientos recientes. |
| Categorías | Alta, búsqueda, edición y activación/desactivación; nombres sin duplicados. |
| Libros | Búsqueda y filtros, detalle, alta/edición y desactivación; escuelas de MySQL y portada JPEG en LONGBLOB. |
| Ejemplares | Altas múltiples, códigos únicos, ubicación y estados protegidos contra operaciones activas. |
| Reservas | Consulta, filtros, registro en atención, cancelación, liberación de vencidas y recojo. |
| Préstamos | Entrega desde una reserva pendiente y vigente, con comparación facial del estudiante. |
| Devoluciones | Condición y observaciones; cierra el préstamo y actualiza el ejemplar. Un libro dañado queda no disponible. |
| Usuarios | Búsqueda por código/nombre/correo, escuela, estado e historial; activar/desactivar estudiantes. |
| Inventario | Ejemplares, disponibilidad, ubicación y últimos 100 movimientos consultables por búsqueda. |
| Reportes | Fechas del periodo en hora de Lima; libros solicitados, préstamos mensuales, reservas, devoluciones, vencidos y stock; descarga CSV. |

### Acceso local de desarrollo

Abre `http://127.0.0.1:8000/` y pulsa **Panel del bibliotecario**, debajo de
Explorar Catálogo. El botón abre una sesión local de una hora y crea o reutiliza
el operador técnico sin contraseña descrito más abajo. No necesitas ejecutar el
comando de acceso. El botón solo aparece con `DEBUG=True` y una petición local;
su ruta exige POST, CSRF y las mismas restricciones de equipo y host. Se retirará
cuando se integre el login definitivo. Visitar la página principal no crea cuentas.

Como alternativa, se conserva el acceso desde la terminal:

No se implementó el registro ni el login definitivo del bibliotecario. Para probar
el panel se genera desde la terminal un enlace firmado, de un solo uso y válido
durante cinco minutos. La sesión dura una hora. Requiere `DEBUG=True`, cliente
local y host `localhost` o loopback; una sesión de desarrollo tampoco puede usar
las rutas del panel desde otro equipo. No funciona detrás de un encabezado
`X-Forwarded-For`.

Primera terminal, desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Segunda terminal, si todavía no existe un bibliotecario:

```powershell
.\.venv\Scripts\python.exe manage.py sesion_bibliotecario --crear-operador
```

**Esta opción crea una única fila técnica en `usuario`**, con rol `BIBLIOTECARIO`
y contraseña inutilizable. Es necesaria para las claves foráneas de préstamos,
devoluciones y movimientos. Solo se crea cuando se ejecuta explícitamente esa
opción o al pulsar el botón local; las siguientes entradas reutilizan la misma fila. No es un formulario
de registro ni permite entrar con contraseña. Durante las pruebas automáticas
no se ejecuta esta creación ni se modifica `usuario`.

Si ya existe un bibliotecario activo, utiliza su ID:

```powershell
.\.venv\Scripts\python.exe manage.py sesion_bibliotecario --operador 9
```

Sustituye `9` por el ID real. Abre el enlace que imprime la terminal y confirma
«Entrar al panel». No compartas ese enlace. Para otro puerto añade `--puerto 8001`
y ejecuta el servidor en ese mismo puerto.

### Flujo para comprobar la atención

1. Crea una categoría, un libro con portada y sus ejemplares iniciales.
2. En Reservas, registra una para un estudiante activo y un ejemplar disponible.
3. Pulsa Atender, indica el vencimiento y pide al estudiante que acepte la
   comparación y realice la captura automática existente de dos segundos.
4. Confirma el préstamo. Se compara con la fotografía registrada del estudiante
   de esa reserva, se valida nuevamente en el servidor y se registra el resultado
   en `validacion_facial`. Un rostro distinto no genera préstamo.
5. Registra su devolución desde Préstamos. Comprueba los estados, movimientos y
   reportes. Un segundo envío no permite duplicar préstamo ni devolución.

La inferencia se ejecuta antes de bloquear filas. Después se vuelven a comprobar
la cuenta, la huella de la foto, el plazo y los estados dentro de una transacción.
Reservas, préstamos, devoluciones y sus movimientos se guardan juntos con bloqueos
de filas. La captura del recojo no reemplaza la fotografía del registro.

### Vencimientos

Las pantallas calculan los vencimientos al consultar, sin escribir por un GET.
Para liberar automáticamente las reservas vencidas y persistir los estados de
préstamos vencidos, programa con el Programador de tareas de Windows el comando:

```powershell
.\.venv\Scripts\python.exe manage.py sincronizar_biblioteca --operador 9
```

Usa el ID real de un bibliotecario activo y la raíz del proyecto como directorio
de trabajo. El comando registra los movimientos al liberar ejemplares. También
puedes pulsar «Vencer y liberar» en una reserva vencida. No se instala un
planificador adicional ni se configura una tarea del sistema automáticamente.

### Archivos del panel y validación

- Vistas por módulo en `app/views/`; permisos compartidos en `panel_comun.py`.
- Formularios en `app/forms/` y reglas/transacciones en `app/services/`.
- Acceso local: `desarrollo_service.py`, `bibliotecario_view.py` y el comando
  `sesion_bibliotecario`. Vencimientos: `sincronizar_biblioteca`.
- Layout, pantallas y parciales en `app/templates/bibliotecario/`; navegación en
  `app/templates/partials/sidebar.html`. El parcial facial compartido admite el
  consentimiento específico del recojo y conserva los textos de registro y demo.
- `app/static/css/bibliotecario.css`, `js/bibliotecario.js` y `js/prestamos.js`.
  Se reutiliza `facial.js` sin cambiar el detector ni el comparador existentes.
- `config/urls.py`, este README y las pruebas `test_bibliotecario.py` y
  `test_panel_integracion.py`. No se eliminan archivos de la versión refactorizada.

Las pruebas del panel cubren permisos, CSRF, acceso local y caducidad/reutilización
del enlace, portadas, escuelas, estados y movimientos, préstamo tras la comparación,
rechazos, duplicados y devoluciones. Las escrituras y resultados de comparación
utilizan dobles: no acreditan una entrega física realizada con una cámara real
ni insertan operaciones en la base de datos. La comprobación del navegador usa
lecturas reales de MySQL e identidad solo en memoria para revisar las pantallas.

Queda pendiente integrar las credenciales definitivas del bibliotecario y
configurar la ejecución periódica del comando de vencimientos en el equipo.

Resultado anterior del panel del bibliotecario: `manage.py check` sin incidencias y 93 pruebas
aprobadas. Se revisaron 14 pantallas/formularios en Edge a 1440 y 390 píxeles,
el menú móvil, la descarga CSV y la interfaz del recojo con respuesta simulada,
sin errores JavaScript ni estáticos nuevos ausentes. Las dos fotografías de
fondo que faltaban en las páginas públicas siguen pendientes de añadir.
Se verificó que las definiciones y las huellas de todas las filas de las 11
tablas son idénticas al estado previo; también se conservaron `settings.py`,
los modelos, los módulos faciales y las interfaces públicas protegidas.

## Panel del estudiante

Inicia sesión con tu cuenta de estudiante en `http://127.0.0.1:8000/login/`.
El destino es `/mi-cuenta/`. La sesión local de bibliotecario sigue siendo
independiente: cierra esa sesión antes de iniciar como estudiante.

El panel utiliza navegación horizontal y tarjetas, con un diseño distinto al
administrativo. Incluye bienvenida por nombre, buscador, contadores personales,
avisos, libros disponibles y recientes, y recomendaciones por escuela profesional.
Cuando el bibliotecario active un libro aparecerá en el catálogo sin sincronización
manual ni duplicar datos.

| Ruta | Funcionalidad |
| --- | --- |
| `/mi-cuenta/` | Bienvenida, recomendaciones y próximos plazos. |
| `/mi-cuenta/catalogo/` | Búsqueda por título, autor o ISBN; categoría, escuela y disponibilidad. |
| `/mi-cuenta/libros/ID/` | Detalle, portada desde MySQL y disponibilidad real. |
| `/mi-cuenta/libros/ID/reservar/` | Captura, detección de vida, comparación y confirmación. |
| `/mi-cuenta/reservas/` | Reservas propias y filtros por estado. |
| `/mi-cuenta/reservas/ID/` | Datos y fecha límite de una reserva propia. |
| `/mi-cuenta/prestamos/` | Préstamos activos y vencidos, fechas y días restantes. |
| `/mi-cuenta/historial/` | Reservas, préstamos y devoluciones; fecha, tipo y estado; paginación. |
| `/mi-cuenta/perfil/` | Datos personales, estado facial y cambio seguro de contraseña. |

### Reglas y confirmación facial

- Solo una cuenta activa con rol `ESTUDIANTE` puede usar estas rutas. Los listados,
  detalles, cancelaciones e historial se limitan al usuario de la sesión, sin
  aceptar otro ID de usuario desde el navegador.
- Máximo tres reservas pendientes vigentes y tres préstamos activos. No se admite
  una nueva reserva con préstamos vencidos ni para un libro ya reservado o prestado
  al mismo estudiante. Estas reglas se comprueban antes y después de la comparación.
- Se conserva la cámara compartida: un rostro centrado, iluminado, nítido y estable
  durante dos segundos, con guía y seguimiento dinámico. El consentimiento es
  obligatorio y la captura se valida nuevamente en el servidor.
- La reserva añade detección pasiva de vida con los dos modelos ONNX MiniFASNet de
  DeepFace, con confianza mínima de 0,80, y después compara con la fotografía propia
  mediante el Facenet512 existente. Un error de cualquiera de los modelos bloquea
  la autorización; no se sustituye por una aceptación automática.
- La autorización dura dos minutos, está vinculada a cuenta, libro, sesión, hash de
  contraseña y huella de la foto registrada. Se almacena sin imágenes en una sesión
  interna temporal de `django_session` y se consume una sola vez al confirmar.
- Confirmar bloquea un ejemplar disponible y la cuenta, comprueba de nuevo las
  restricciones y guarda reserva `PENDIENTE`, validación facial, estado `RESERVADO`
  y movimiento en una misma transacción. El plazo de recojo es de 24 horas.
  Los bloqueos y la autorización consumible evitan asignar dos veces un ejemplar
  o confirmar dos veces la misma autorización.
- Cancelar una reserva propia libera el ejemplar y registra el movimiento. Al
  visitar el panel, JavaScript solicita por POST la liberación de reservas propias
  vencidas. Los GET no modifican datos. Para vencimientos de cuentas que no visiten
  el panel, utiliza el comando periódico `sincronizar_biblioteca` explicado arriba.
- Los préstamos y devoluciones registrados por el bibliotecario se consultan en
  los mismos modelos: sus cambios se ven al actualizar la página del estudiante.

La detección de vida es pasiva, no un desafío de movimientos o parpadeos. Depende
de la cámara y la iluminación y no garantiza impedir todos los ataques. Debe
comprobarse presencialmente con las cámaras de uso antes de operar con estudiantes.

Los dos archivos de pesos se prepararon en `.venv/.deepface/weights/`, junto al
Facenet512 existente. No se instalaron paquetes ni se creó otro entorno. Los pesos
no forman parte del repositorio; al trasladar el proyecto se deben conservar o
dejar que DeepFace los descargue en ese directorio con conexión a Internet.

### Perfil y privacidad

El perfil muestra el estado del registro facial y no publica el LONGBLOB biométrico.
Rol, escuela y fotografía no se editan desde ese formulario. Cambiar la contraseña
exige la actual, coincidencia de ambas nuevas y los validadores existentes de Django;
rechaza reutilizar la actual. Solo actualiza el hash del campo `password`, manteniendo
la sesión actual y haciendo inválidas las otras sesiones de esa cuenta.

### Archivos de esta ampliación

- `app/views/estudiante_view.py`: inicio, reservas, préstamos, historial y perfil.
- `app/views/libro_view.py` y `reserva_view.py`: catálogo y operaciones de reserva;
  se conserva la gestión administrativa y se comparte la respuesta de portadas.
- Servicios `estudiante_service.py`, `libro_service.py`, `reserva_service.py` y
  `panel_service.py`: consultas comunes, permisos, filtros, reglas y transacciones.
- `app/forms/historial_form.py` y `usuario_form.py`: filtros personales y contraseña.
- `app/backend/reconocimiento_facial/vitalidad.py`: antisuplantación ONNX, sin
  cambiar `deteccion.py`, `verificacion.py`, `facial_service.py` ni `facial.js`.
- Plantillas de `app/templates/estudiante/`, parcial de tarjetas y consentimiento
  específico de reserva en el componente facial compartido.
- `app/static/css/estudiante.css`, `js/libros.js` y `js/reservas.js`: estilos
  encapsulados para el panel y coordinación de la captura compartida.
- `config/urls.py`, `app/tests/test_estudiante.py` y ajustes de pruebas anteriores
  para el nuevo destino del estudiante y la cancelación de reservas propias.

Se mantienen los 11 modelos, las tablas y sus datos, la conexión en `settings.py`,
los formularios de acceso/registro y el panel administrativo. No se elimina ningún
archivo de la versión anterior, ni se ejecutan migraciones, commits o push.

### Comprobación

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test app --verbosity 1
.\.venv\Scripts\python.exe manage.py runserver
```

Las pruebas no crean una base de datos de prueba ni escriben en MySQL: utilizan
dobles para las escrituras, autorizaciones temporales y respuestas faciales. Se
comprueban restricciones, falta de stock, autorización vencida/reutilizada, vínculos
de identidad, cancelaciones, expiraciones, privacidad, roles, CSRF y contraseñas.
La revisión en Edge comprueba consultas de lectura reales, pantallas a 1440 y 390
píxeles, filtros, tarjetas y el flujo visual con respuesta facial simulada.

Resultado: `manage.py check` sin incidencias y **120 pruebas aprobadas**.
Las pantallas se revisaron en escritorio y móvil sin errores JavaScript ni
estáticos ausentes. Ambos modelos ONNX de detección de vida ejecutaron una
inferencia real con una imagen sintética, sin usar fotografías personales.
Las definiciones y huellas de filas de las 11 tablas coincidieron con el estado
inicial, al igual que los archivos protegidos de configuración, modelos y captura.
Quedan la comprobación presencial con cámara y una operación real autorizada,
y configurar el comando periódico de vencimientos para estudiantes ausentes.
