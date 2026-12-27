<div align="center">

<h2>UNIVERSIDAD NACIONAL MICAELA BASTIDAS DE APURÍMAC</h2>

<strong>FACULTAD DE INGENIERÍA</strong>

<strong>ESCUELA ACADÉMICO PROFESIONAL DE INGENIERÍA INFORMÁTICA Y SISTEMAS</strong>

<img src="logo-eapis.webp" alt="Logo de Ingeniería Informática y Sistemas - UNAMBA" width="155">

<h1>Sistema web de gestión bibliotecaria con verificación facial para la Universidad Nacional Micaela Bastidas de Apurímac</h1>

<p><strong>Asignatura:</strong> Gerencia de proyectos de tecnologías de información</p>
<p><strong>Docente:</strong> Ing. Virgilio Martinez Duran</p>
<p><strong>Estudiantes:</strong><br>Ventura Ramos Royer Rivaldo<br>Maldonado Alejandro Braulio</p>

<p><strong>Abancay - Apurímac</strong><br>2026</p>

</div>

---

## Contenido

- [Descripción del proyecto](#1-descripción-del-proyecto)
- [Funcionalidades](#2-funcionalidades)
- [Arquitectura del sistema](#3-arquitectura-del-sistema)
- [Tecnologías utilizadas](#4-tecnologías-utilizadas)
- [Estructura del proyecto](#5-estructura-del-proyecto)
- [Verificación facial](#6-verificación-facial)
- [Base de datos y seguridad](#7-base-de-datos-y-seguridad)
- [Instalación y ejecución](#8-instalación-y-ejecución)
- [Guía de evaluación](#9-guía-de-evaluación)
- [Solución de problemas](#10-solución-de-problemas)

## 1. Descripción del proyecto

Biblioteca Inteligente UNAMBA es un sistema web orientado a la gestión de los recursos bibliográficos de la biblioteca física de la Universidad Nacional Micaela Bastidas de Apurímac. Permite consultar la disponibilidad de libros, gestionar reservas, controlar los préstamos y registrar las devoluciones de ejemplares.

El proyecto incorpora verificación facial para comprobar la identidad del estudiante en las operaciones que lo requieren, utilizando fotografías de referencia y modelos de inteligencia artificial previamente entrenados.

**Objetivo:** facilitar la gestión de las operaciones bibliotecarias, mejorar el control de ejemplares y reducir el riesgo de suplantación de identidad.

## 2. Funcionalidades

| Área | Funcionalidades |
|---|---|
| Pública | Página principal, catálogo de libros, filtros, detalles y recomendaciones. |
| Estudiante | Registro, inicio de sesión, recuperación de contraseña, catálogo, reservas con verificación facial, préstamos, historial y perfil. |
| Bibliotecario | Gestión de libros, categorías, recomendaciones, ejemplares, inventario, reservas, recojo, préstamos, devoluciones, usuarios y reportes. |
| Bibliotecario autorizado | Registro de nuevos bibliotecarios mediante el permiso interno `es_admin`. |

Existen dos roles de negocio: `ESTUDIANTE` y `BIBLIOTECARIO`. El permiso `es_admin` no constituye un tercer rol.

## 3. Arquitectura del sistema

El sistema emplea una **arquitectura monolítica** desarrollada con Django, bajo el patrón **MVT (Model - View - Template)**, complementado con formularios, servicios y un módulo especializado de reconocimiento facial.

El backend y el frontend pertenecen a la misma aplicación: Django recibe solicitudes, ejecuta la lógica de negocio y renderiza las plantillas o devuelve respuestas JSON. El reconocimiento facial se ejecuta dentro del proceso de Python; no es un microservicio independiente.

```mermaid
flowchart TD
    A[Navegador - HTML, CSS y JavaScript] --> B[URLs de Django]
    B --> C[Vistas]
    C --> D[Formularios]
    C --> E[Servicios de negocio]
    D --> E
    E --> F[Modelos y ORM de Django]
    F <--> G[(MySQL)]
    E --> H[Módulo de reconocimiento facial]
    C --> H
    H <--> I[Fotografías privadas y pesos de modelos]
    C --> J[Plantillas HTML o respuesta JSON]
    J --> A
```

| Componente | Responsabilidad |
|---|---|
| URLs | Direccionan las solicitudes hacia las vistas correspondientes. |
| Views | Reciben solicitudes HTTP, coordinan operaciones y devuelven respuestas. |
| Forms | Validan, normalizan y procesan los campos recibidos. |
| Services | Ejecutan las reglas de negocio y coordinan las operaciones sobre los datos. |
| Models | Representan las tablas y relaciones, utilizando el ORM de Django. |
| Templates y archivos estáticos | Presentan la información y permiten la interacción del usuario. |
| Reconocimiento facial | Procesa fotografías, valida capturas y compara rostros. |

No todas las solicitudes requieren todas las capas; algunas vistas y formularios consultan los modelos directamente.

## 4. Tecnologías utilizadas

| Tecnología | Versión de referencia | Uso |
|---|---|---|
| Python | 3.11 | Lenguaje del backend. |
| Django | 5.2.19 | Framework web, ORM, sesiones, formularios y plantillas. |
| MySQL | 8 | Almacenamiento de datos relacionales. |
| mysqlclient | 2.3.1 | Conexión entre Django y MySQL. |
| HTML, CSS y JavaScript | Nativos | Interfaz, diseño y comunicación con el backend. |
| OpenCV (opencv-python) | 4.10.0.84 | Decodificación, detección, calidad y recorte de imágenes. |
| DeepFace | 0.0.104 | Comparación de fotografías mediante FaceNet512. |
| ONNX Runtime | 1.31.1 | Inferencia de modelos faciales en formato ONNX. |
| NumPy | 2.2.6 | Representación y procesamiento de imágenes como matrices. |
| python-dotenv | 1.1.1 | Carga de variables de entorno. |

Las versiones indicadas son las del entorno de referencia. El archivo [requirements.txt](backend/requirements.txt) es la referencia de instalación de dependencias de la copia entregada.

## 5. Estructura del proyecto

```text
Biblioteca_UNAMBA_WEB/
├── backend/
│   ├── app/
│   │   ├── forms/
│   │   ├── models/
│   │   ├── reconocimiento_facial/
│   │   ├── services/
│   │   ├── views/
│   │   ├── recuperacion_urls.py
│   │   ├── seguridad.py
│   │   └── apps.py
│   ├── config/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── templates/
│   │   ├── bibliotecario/
│   │   ├── estudiante/
│   │   ├── public/
│   │   ├── usuario/
│   │   └── base.html
│   └── static/
│       ├── css/
│       ├── js/
│       └── img/
├── .venv/              Entorno virtual local (puede no estar en Git)
├── env/                Recursos y pesos faciales locales
├── rostros/            Fotografías privadas generadas por la aplicación
├── .env.example
├── .gitignore
├── logo-eapis.webp
└── README.md
```

### Backend

| Carpeta o archivo | Descripción |
|---|---|
| `config/` | Configuración general, conexión con MySQL y rutas. |
| `app/models/` | Modelos de usuarios, libros, ejemplares, reservas, préstamos, devoluciones y demás entidades. |
| `app/forms/` | Formularios para registro, autenticación y operaciones bibliotecarias. |
| `app/services/` | Servicios de usuarios, libros, reservas, préstamos, inventario y reportes. |
| `app/views/` | Vistas para inicio, estudiante, bibliotecario, usuario, reconocimiento facial y recuperación. |
| `app/reconocimiento_facial/` | Validación, detección, almacenamiento, comparación y comprobación de vitalidad. |
| `app/seguridad.py` | Autenticación y control de permisos. |
| `manage.py` | Comandos administrativos de Django. |
| `requirements.txt` | Dependencias de Python. |

### Frontend

- `templates/public/`: interfaces públicas del sistema.
- `templates/estudiante/`: catálogo, reservas, préstamos, historial y perfil.
- `templates/bibliotecario/`: panel y módulos de gestión bibliotecaria.
- `templates/usuario/`: acceso, registro y recuperación de contraseña.
- `templates/base.html`: estructura HTML reutilizable.
- `static/css/`: hojas de estilos.
- `static/js/`: eventos, validaciones de interfaz, cámara y solicitudes al backend.
- `static/img/`: imágenes y recursos gráficos.

La carpeta `.venv` contiene las dependencias instaladas de Python, mientras que `env` conserva los recursos de los modelos faciales. Son carpetas con funciones distintas.

## 6. Verificación facial

El reconocimiento facial se integra tanto en el registro del estudiante como en las operaciones que requieren verificar su identidad.

### Archivos principales

| Archivo | Función |
|---|---|
| `deteccion_rostro.py` | Decodifica imágenes JPEG, detecta rostros con Haar Cascade de OpenCV y evalúa posición, tamaño, iluminación y nitidez. |
| `validacion_captura.py` | Comprueba estabilidad de las muestras y genera o verifica certificados firmados de captura. |
| `almacenamiento_fotos.py` | Guarda, recupera y actualiza las fotografías privadas. |
| `deteccion_suplantacion.py` | Utiliza FasNet mediante ONNX para estimar si el rostro presentado es real. |
| `comparacion_rostros.py` | Compara dos fotografías con DeepFace, FaceNet512 y distancia coseno. |

### Registro de estudiantes

1. El navegador solicita acceso a la cámara y envía fotogramas JPEG al servidor.
2. OpenCV comprueba que exista un único rostro con posición, escala, iluminación y nitidez adecuadas.
3. El servidor comprueba la estabilidad de las muestras y emite un certificado firmado que contiene una huella SHA-256 de la captura.
4. Al registrar, el backend verifica el certificado (vigencia de 600 segundos), el consentimiento y la coincidencia de la huella.
5. La fotografía se recorta a 256 × 256 píxeles y se almacena como JPG en `rostros/`. La base de datos conserva la ruta de la fotografía.

La firma y SHA-256 protegen la integridad de la captura aprobada; no verifican por sí solos la identidad ni la vitalidad.

### Reserva de libros y recojo

En la reserva se recupera la fotografía registrada y se obtiene una nueva captura. Se comprueba la vitalidad y se realiza una comparación facial 1:1 mediante FaceNet512, que genera representaciones de 512 dimensiones y compara su distancia coseno.

Si la comparación es positiva, se emite una prueba de verificación de reserva con vigencia de 120 segundos. Al confirmar la operación, el backend valida nuevamente la prueba, la disponibilidad del ejemplar y las restricciones del estudiante. Después registra la reserva, la validación facial y la actualización del inventario.

Durante el recojo del libro también se realiza una comparación facial. La detección de suplantación ayuda a reducir el riesgo, pero no garantiza una protección absoluta.

## 7. Base de datos y seguridad

El proyecto utiliza MySQL y modelos Django con `managed = False`, vinculados a las tablas de negocio ya existentes. Por ello, la estructura actual de esas tablas debe importarse desde un respaldo actualizado; las migraciones de Django no sustituyen ese respaldo.

Entidades principales: usuario, escuela profesional, categoría, libro, ejemplar, reserva, préstamo, devolución, validación facial y movimiento de inventario, además de las relaciones y recomendaciones bibliográficas.

Medidas de seguridad implementadas:

- Contraseñas almacenadas mediante hash y comprobadas con las utilidades de Django.
- Autenticación mediante sesiones almacenadas en la base de datos.
- Validación de usuarios activos, roles y permisos en el servidor.
- Protección CSRF de formularios y solicitudes POST.
- Certificados firmados con vigencia limitada para las capturas y operaciones faciales.
- Transacciones para mantener la consistencia de las operaciones bibliotecarias.
- Almacenamiento privado de fotografías.
- Recuperación de contraseña mediante enlace temporal; la versión revisada configura el envío de correo por consola para pruebas locales.

No se deben publicar las credenciales de MySQL, las claves de firma, los respaldos con datos personales ni las fotografías faciales de usuarios reales.

## 8. Instalación y ejecución

Las siguientes instrucciones están orientadas a Windows y PowerShell, desde la raíz del proyecto.

### 8.1. Requisitos previos

- Python 3.11 (entorno de referencia: 3.11.9).
- MySQL Server 8 en funcionamiento.
- MySQL Workbench, opcional para administrar la base de datos.
- Una cámara web disponible para evaluar la verificación facial.
- Respaldo actualizado de la base de datos proporcionado junto con el proyecto.
- Recursos de los modelos faciales en `env/.deepface/weights/`.

No se requiere Node.js ni un servidor frontend independiente.

### 8.2. Obtener el proyecto

Descomprimir el ZIP entregado o, si se dispone de acceso al repositorio, ejecutar:

```powershell
git clone https://github.com/MaldonadoAB/Biblioteca_UNAMBA_WEB.git
cd Biblioteca_UNAMBA_WEB
```

Abrir la carpeta raíz en Visual Studio Code.

### 8.3. Preparar la base de datos

1. Iniciar el servicio MySQL y conectarse mediante MySQL Workbench.
2. Seleccionar **Server > Data Import**.
3. Elegir **Import from Self-Contained File** y seleccionar el respaldo actualizado entregado.
4. Importar el esquema `biblioteca_unamba` y comprobar sus tablas.
5. Verificar el usuario, contraseña y puerto de la instancia local.

Utilizar el respaldo actualizado, no un script antiguo incompatible con las columnas del modelo actual. Para la evaluación se recomienda una base de datos con datos de demostración, sin fotografías ni datos personales reales.

### 8.4. Configurar la conexión directamente en settings.py

Abrir el archivo `backend/config/settings.py` en Visual Studio Code y localizar el bloque `DATABASES`.

Modificar los valores predeterminados de la conexión para que correspondan a la instalación MySQL del docente:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.getenv("DB_NAME", "biblioteca_unamba"),
        "USER": os.getenv("DB_USER", "root"),
        "PASSWORD": os.getenv("DB_PASSWORD", ""),
        "HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("DB_PORT", "3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }
}
```

- `NAME`: nombre de la base de datos importada.
- `USER`: usuario de MySQL del docente.
- `PASSWORD`: contraseña de ese usuario. Si no tiene contraseña, dejar el valor vacío (`""`).
- `HOST`: dirección del servidor MySQL local.
- `PORT`: puerto utilizado por MySQL (3306 o 3307, según su instalación).

Para esta instalación local no es necesario crear un archivo `.env`. Las llamadas a `os.getenv()` utilizan el segundo argumento como valor predeterminado cuando la variable de entorno no está definida. Si existen variables de entorno previas, estas tienen prioridad; comprobar que no contradigan la configuración deseada.

Guardar los cambios antes de iniciar Django. No subir a GitHub las credenciales privadas que se utilicen en el equipo del docente.

### 8.5. Preparar Python y las dependencias

Comprobar la versión de Python:

```powershell
py -3.11 --version
```

Si el ZIP incluye `.venv`, verificar si funciona en el equipo:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
```

Los entornos virtuales no son completamente portables. Si falla alguna comprobación o la ruta de Python cambió, crear uno nuevo sin eliminar el original:

```powershell
py -3.11 -m venv .venv_docente
.\.venv_docente\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv_docente\Scripts\python.exe -m pip check
```

Los comandos siguientes utilizan `.venv`. Si se creó `.venv_docente`, sustituir ese nombre en las rutas. Invocar directamente el ejecutable evita problemas de políticas de activación de PowerShell.

### 8.6. Verificar los modelos faciales

En la copia completa del proyecto, comprobar la presencia de los recursos locales:

```powershell
Get-ChildItem -Force env/.deepface/weights
```

Los archivos ONNX del entorno de referencia son:

- `facenet512_weights.onnx`
- `2.7_80x80_MiniFASNetV2.onnx`
- `4_0_0_80x80_MiniFASNetV1SE.onnx`

Si no están incluidos, será necesario disponer de los recursos compatibles con la versión de las librerías antes de evaluar el reconocimiento facial. No confundir esta carpeta con el entorno virtual Python.

### 8.7. Comprobar e iniciar la aplicación

```powershell
.\.venv\Scripts\python.exe backend/manage.py check
.\.venv\Scripts\python.exe backend/manage.py migrate
.\.venv\Scripts\python.exe backend/manage.py runserver
```

Las migraciones preparan las tablas internas de Django, como las de sesiones, cuando corresponda. Las tablas de negocio deben existir previamente en MySQL.

Abrir en el navegador: **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**.

El servidor de desarrollo se utiliza únicamente para ejecución y evaluación local.

## 9. Guía de evaluación

Para verificar el funcionamiento de la aplicación:

1. Abrir la página de inicio y consultar el catálogo público.
2. Registrar un estudiante de prueba con código, correo institucional, escuela y una fotografía propia, aceptando el consentimiento facial.
3. Iniciar sesión y seleccionar un libro disponible.
4. Capturar el rostro, verificar la identidad y confirmar una reserva.
5. Iniciar sesión con una cuenta de bibliotecario de demostración proporcionada por los integrantes.
6. Revisar la reserva, verificar el recojo, registrar el préstamo y posteriormente la devolución.
7. Consultar la disponibilidad del ejemplar y los reportes.
8. Probar la recuperación de contraseña de una cuenta de demostración; si el correo está configurado en consola, revisar el enlace en la terminal del servidor.

El docente debe utilizar credenciales de demostración comunicadas por separado. El correo de consola no envía mensajes a un buzón real.

## 10. Solución de problemas

| Problema | Verificación o solución |
|---|---|
| Python no se encuentra | Instalar Python 3.11 y comprobar `py -3.11 --version`. |
| El entorno virtual no funciona | Crear uno nuevo e instalar las dependencias. |
| Error de conexión MySQL | Revisar el servicio, puerto, usuario, contraseña y nombre de la base en `backend/config/settings.py`. |
| Tabla o columna inexistente | Importar un respaldo actualizado compatible con los modelos y ejecutar las migraciones de Django cuando corresponda. |
| La cámara no abre | Permitir el acceso a la cámara y abrir la aplicación mediante localhost. |
| Falla la comparación facial | Revisar dependencias, recursos ONNX y los mensajes de la terminal. |
| No llega un correo de recuperación | Revisar el backend de correo configurado; si se utiliza consola, el enlace aparece en la terminal. |

---

**Repositorio:** [MaldonadoAB/Biblioteca_UNAMBA_WEB](https://github.com/MaldonadoAB/Biblioteca_UNAMBA_WEB)

Proyecto académico desarrollado para la asignatura de Gerencia de proyectos de tecnologías de información — UNAMBA, 2026.
