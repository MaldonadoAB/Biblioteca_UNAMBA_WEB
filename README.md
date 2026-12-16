# Biblioteca Inteligente UNAMBA

Sistema web para gestionar el catálogo, las reservas, los préstamos y las devoluciones de una biblioteca universitaria, con validación de identidad mediante reconocimiento facial.

Este es el documento principal del repositorio. La documentación técnica describe la implementación actual y está organizada para consultar el proyecto o estudiar su arquitectura.

## Documentación

| Documento | Qué explica |
|---|---|
| [Arquitectura del sistema](docs/ARQUITECTURA_ACTUAL.md) | Modelo MVT, capas, dominios, vistas C4 y funcionamiento de cada módulo. |
| [Mapa de archivos](docs/MAPA_DE_ARCHIVOS.md) | Árbol del proyecto y ubicación de los archivos que se deben leer o modificar. |
| [Diagramas C4](docs/diagramas/) | Imágenes SVG y fuentes Mermaid `.mmd` de los cuatro niveles. |

## Qué hace el sistema

| Área | Funcionalidades |
|---|---|
| Pública | Página principal, recomendaciones, catálogo, filtros, detalles y portadas. |
| Estudiante | Registro, inicio de sesión, catálogo, reservas con validación facial, préstamos, historial y perfil. |
| Bibliotecario | Libros, categorías, recomendaciones, ejemplares, inventario, reservas, recojo, préstamos, devoluciones, estudiantes y reportes CSV. |

El reconocimiento facial interviene en los flujos que lo requieren, como el registro de fotografía, la verificación para reservar y el recojo. Las fotografías permanecen en un directorio privado.

## Arquitectura general

Se utiliza una **arquitectura monolítica Django**, con el patrón **MVT —Modelo, Vista y Plantilla—**. El código se organiza en capas de responsabilidad y módulos por dominio.

![C4 nivel 2: aplicación Django, navegador, MySQL y almacenamiento local](docs/diagramas/c4_contenedores.svg)

La aplicación Django se ejecuta como una unidad. Dentro de ella están la autenticación, las vistas, los formularios, los servicios de negocio, el ORM y el motor facial. La separación entre `backend/` y `frontend/` organiza los archivos: las plantillas siguen siendo renderizadas por Django.

En los diagramas C4, «contenedor» identifica una aplicación o un almacén de datos. No indica que el proyecto utilice Docker.

## Tecnologías utilizadas

Las versiones de dependencias corresponden a [backend/requirements.txt](backend/requirements.txt).

| Tecnología | Versión o referencia | Uso en el proyecto |
|---|---|---|
| Python | 3.11, según la referencia del entorno | Lenguaje del backend y del procesamiento facial. |
| Django | 5.2.19 | Rutas, MVT, formularios, ORM, sesiones, CSRF y respuestas web. |
| MySQL | 8, según la referencia del entorno | Persistencia relacional de las operaciones y de las sesiones Django. |
| mysqlclient | 2.3.1 | Conexión entre Django y MySQL. |
| HTML y plantillas Django | Sintaxis de Django Templates | Estructura de páginas, formularios y contenido generado en el servidor. |
| CSS | CSS nativo | Presentación, navegación, diseños adaptables y animaciones. |
| JavaScript | JavaScript del navegador | Eventos, formularios, solicitudes HTTP y captura de cámara. |
| OpenCV | opencv-python 4.10.0.84 | Decodificación, detección, calidad y preparación de imágenes. |
| DeepFace | 0.0.104 | Comparación facial 1:1 con el modelo `Facenet512`. |
| ONNX Runtime | 1.31.1 | Ejecución del modelo ONNX utilizado para vitalidad. |
| NumPy | 2.2.6 | Representación y procesamiento de matrices de imagen. |
| python-dotenv | 1.1.1 | Carga de variables de configuración desde `.env`. |

El navegador entrega la imagen; el backend realiza las comprobaciones de captura e identidad. La comparación facial se ejecuta dentro de Django.

## Organización del proyecto

```text
Biblioteca_UNAMBA_WEB/
├── backend/
│   ├── config/                  Configuración, rutas, ASGI y WSGI
│   ├── app/
│   │   ├── seguridad.py         Autenticación, sesiones y permisos
│   │   ├── forms/               Formularios y validaciones de entrada
│   │   ├── models/              Entidades y relaciones del dominio
│   │   ├── views/               Solicitudes y respuestas de cada área
│   │   ├── services/            Reglas, consultas y operaciones
│   │   └── reconocimiento_facial/ Procesamiento y fotografías privadas
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── templates/               Plantillas renderizadas por Django
│   └── static/                  CSS, JavaScript e imágenes
├── database/                    SQL de referencia
├── docs/                        Arquitectura, mapa y diagramas
├── .venv/                       Entorno Python existente
├── env/                         Recursos y pesos faciales locales
├── rostros/                     Fotografías privadas
├── .env.example
├── .gitignore
└── README.md
```

Consulta el [árbol completo](docs/MAPA_DE_ARCHIVOS.md) para ver todos los archivos.

## Cómo está construido

1. `config/urls.py` relaciona cada dirección con una función de vista.
2. Los middleware y `seguridad.py` gestionan la sesión y los permisos.
3. Las vistas leen la solicitud y utilizan formularios cuando deben convertir o validar datos.
4. Los servicios coordinan las reglas de negocio, el reconocimiento facial y las operaciones sobre inventario.
5. Los modelos representan las tablas y relaciones consultadas mediante el ORM.
6. Las plantillas generan HTML con los contextos proporcionados por las vistas.
7. CSS y JavaScript completan la presentación y la interacción en el navegador.

Esta secuencia describe las responsabilidades principales. No todas las peticiones necesitan todas las capas: por ejemplo, una consulta de catálogo no requiere procesamiento facial. Algunas vistas y formularios también consultan modelos directamente.

## Ejecución local

Desde la raíz del repositorio, utiliza el entorno Python existente:

```powershell
.\.venv\Scripts\python.exe backend/manage.py check
.\.venv\Scripts\python.exe backend/manage.py runserver
```

La aplicación se abre en `http://127.0.0.1:8000/`. Se requieren la instancia MySQL configurada y, para utilizar reconocimiento facial, los recursos de los modelos correspondientes.

La configuración está en [backend/config/settings.py](backend/config/settings.py). Las variables se cargan desde `.env` cuando existe; [.env.example](.env.example) muestra sus nombres.

| Variables | Propósito |
|---|---|
| `DJANGO_SECRET_KEY` | Clave de firma del proyecto. |
| `DJANGO_DEBUG` | Modo de desarrollo. |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos para las solicitudes. |
| `DB_NAME`, `DB_USER` y `DB_PASSWORD` | Base de datos y credenciales de conexión. |
| `DB_HOST` y `DB_PORT` | Ubicación de la instancia MySQL. |

`DB_PORT` debe corresponder a la instancia utilizada: el ejemplo indica 3306 y el valor predeterminado de `settings.py` es 3307. Las credenciales y fotografías privadas no forman parte de esta documentación.

## Persistencia y operaciones

Los 12 modelos de negocio usan `managed = False` y representan tablas existentes. `database/biblioteca.sql` es una referencia del esquema; la documentación no presupone que ese archivo refleje todas las particularidades de una instancia instalada.

La sincronización de vencimientos se ejecuta mediante los POST existentes del estudiante y de las operaciones bibliotecarias. El estudiante actualiza sus propios registros; el bibliotecario puede ejecutar la sincronización global. No existe una tarea periódica en segundo plano.

El acceso de desarrollo conserva sus restricciones locales. La generación de un enlace está disponible en `services/usuarios.py` mediante `generar_enlace_desarrollo()`, invocable desde la consola estándar de Django. La autenticación está centralizada en `seguridad.py`.

## Lectura recomendada

Para estudiar el sistema, comienza por el [contexto y los contenedores C4](docs/ARQUITECTURA_ACTUAL.md#2-vistas-c4), continúa con las [capas de implementación](docs/ARQUITECTURA_ACTUAL.md#3-capas-de-implementación) y revisa el [flujo de una reserva](docs/ARQUITECTURA_ACTUAL.md#5-flujos-del-sistema). El [mapa de archivos](docs/MAPA_DE_ARCHIVOS.md) enlaza cada responsabilidad con su ubicación en el código.
