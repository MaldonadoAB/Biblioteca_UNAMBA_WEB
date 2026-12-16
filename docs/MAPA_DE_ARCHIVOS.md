# Mapa de archivos del proyecto

Este documento relaciona la estructura del repositorio con sus responsabilidades. Complementa la [guía de arquitectura](ARQUITECTURA_ACTUAL.md) y el [README principal](../README.md).

## Árbol del proyecto

Se muestran los archivos del proyecto. El contenido interno de Git, de los entornos y de las fotografías privadas se omite.

```text
Biblioteca_UNAMBA_WEB/
├── .git/  # Contenido interno o privado omitido
├── .venv/  # Contenido interno o privado omitido
├── backend/
│   ├── app/
│   │   ├── forms/
│   │   │   ├── __init__.py
│   │   │   ├── categoria_form.py
│   │   │   ├── devolucion_form.py
│   │   │   ├── ejemplar_form.py
│   │   │   ├── historial_form.py
│   │   │   ├── libro_form.py
│   │   │   ├── panel_form.py
│   │   │   ├── prestamo_form.py
│   │   │   ├── reporte_form.py
│   │   │   ├── reserva_form.py
│   │   │   └── usuario_form.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── categoria.py
│   │   │   ├── devolucion.py
│   │   │   ├── ejemplar.py
│   │   │   ├── escuela_profesional.py
│   │   │   ├── libro.py
│   │   │   ├── libro_escuela_profesional.py
│   │   │   ├── libro_recomendado.py
│   │   │   ├── movimiento_inventario.py
│   │   │   ├── prestamo.py
│   │   │   ├── reserva.py
│   │   │   ├── usuario.py
│   │   │   └── validacion_facial.py
│   │   ├── reconocimiento_facial/
│   │   │   ├── __init__.py
│   │   │   ├── almacenamiento_fotos.py
│   │   │   ├── comparacion_rostros.py
│   │   │   ├── deteccion_rostro.py
│   │   │   ├── deteccion_suplantacion.py
│   │   │   └── validacion_captura.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── inventario.py
│   │   │   ├── libros.py
│   │   │   ├── prestamos.py
│   │   │   ├── reportes.py
│   │   │   ├── reservas.py
│   │   │   └── usuarios.py
│   │   ├── views/
│   │   │   ├── __init__.py
│   │   │   ├── bibliotecario.py
│   │   │   ├── estudiante.py
│   │   │   ├── inicio.py
│   │   │   ├── reconocimiento_facial.py
│   │   │   └── usuario.py
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   └── seguridad.py
│   ├── config/
│   │   ├── __init__.py
│   │   ├── asgi.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── manage.py
│   └── requirements.txt
├── database/
│   └── biblioteca.sql
├── docs/
│   ├── diagramas/
│   │   ├── c4_codigo_reserva.mmd
│   │   ├── c4_codigo_reserva.svg
│   │   ├── c4_componentes.mmd
│   │   ├── c4_componentes.svg
│   │   ├── c4_contenedores.mmd
│   │   ├── c4_contenedores.svg
│   │   ├── c4_contexto.mmd
│   │   └── c4_contexto.svg
│   ├── ARQUITECTURA_ACTUAL.md
│   └── MAPA_DE_ARCHIVOS.md
├── env/  # Contenido interno o privado omitido
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   ├── bibliotecario.css
│   │   │   ├── estudiante.css
│   │   │   ├── general.css
│   │   │   ├── public.css
│   │   │   ├── reconocimiento_facial.css
│   │   │   └── usuario.css
│   │   ├── img/
│   │   │   ├── campus/
│   │   │   │   ├── aaa.png
│   │   │   │   ├── campus-universitario.png
│   │   │   │   └── facultad-ingenieria.jpg
│   │   │   ├── fondos/
│   │   │   │   └── fondo-dashboard-unamba.png
│   │   │   ├── identidad/
│   │   │   │   ├── logo-acceso.png
│   │   │   │   ├── logo-unamba.png
│   │   │   │   ├── logo-unamba1.png
│   │   │   │   ├── logoo.png
│   │   │   │   └── logoo1.png
│   │   │   └── portadas/
│   │   │       ├── 01_administracion_koontz.webp
│   │   │       ├── 02_seleccion_de_integrales.webp
│   │   │       ├── 03_didactica_educacion_infantil.webp
│   │   │       ├── 04_fundamentos_bases_de_datos.webp
│   │   │       ├── 05_fundamentos_programacion.webp
│   │   │       ├── 06_ingenieria_software.webp
│   │   │       ├── 07_ciencia_politica.webp
│   │   │       ├── 08_introductory_mining_engineering.webp
│   │   │       ├── 09_mecanica_de_materiales.webp
│   │   │       ├── 10_probabilidad_estadistica.webp
│   │   │       └── 11_tecnologia_procesamiento_alimentos.webp
│   │   └── js/
│   │       ├── bibliotecario.js
│   │       ├── estudiante.js
│   │       ├── public.js
│   │       ├── reconocimiento_facial.js
│   │       ├── reservas.js
│   │       └── usuario.js
│   └── templates/
│       ├── bibliotecario/
│       │   ├── categorias.html
│       │   ├── devoluciones.html
│       │   ├── inicio.html
│       │   ├── inventario.html
│       │   ├── libros.html
│       │   ├── prestamos.html
│       │   ├── reportes.html
│       │   ├── reservas.html
│       │   └── usuarios.html
│       ├── estudiante/
│       │   ├── catalogo.html
│       │   ├── historial.html
│       │   ├── inicio.html
│       │   ├── perfil.html
│       │   ├── prestamos.html
│       │   └── reservas.html
│       ├── public/
│       │   ├── catalogo.html
│       │   └── inicio.html
│       ├── usuario/
│       │   └── acceso.html
│       └── base.html
├── rostros/  # Contenido interno o privado omitido
├── .env.example
├── .gitignore
├── backend.zip
└── README.md
```

## Guía de ubicación

| Si necesitas comprender… | Empieza por… |
|---|---|
| Cómo se configura y arranca la aplicación | [settings.py](../backend/config/settings.py), [apps.py](../backend/app/apps.py) y [manage.py](../backend/manage.py). |
| Qué función atiende cada dirección | [config/urls.py](../backend/config/urls.py). |
| Cómo se autentica y autoriza al usuario | [seguridad.py](../backend/app/seguridad.py). |
| Cómo se reciben datos y se produce una respuesta | [views/](../backend/app/views/). |
| Qué datos se solicitan y cómo se validan | [forms/](../backend/app/forms/). |
| Dónde se encuentran las reglas de cada dominio | [services/](../backend/app/services/). |
| Cómo se representan entidades y relaciones | [models/](../backend/app/models/). |
| Cómo se procesa una captura y se compara un rostro | [reconocimiento_facial/](../backend/app/reconocimiento_facial/). |
| Cómo se genera la interfaz | [templates/](../frontend/templates/). |
| Cómo funcionan los estilos y eventos del navegador | [CSS](../frontend/static/css/) y [JavaScript](../frontend/static/js/). |

## Módulos de negocio

| Dominio | Servicio | Vista principal |
|---|---|---|
| Usuarios y perfil | [usuarios.py](../backend/app/services/usuarios.py) | [usuario.py](../backend/app/views/usuario.py), [estudiante.py](../backend/app/views/estudiante.py). |
| Libros, categorías y recomendaciones | [libros.py](../backend/app/services/libros.py) | [inicio.py](../backend/app/views/inicio.py), [estudiante.py](../backend/app/views/estudiante.py), [bibliotecario.py](../backend/app/views/bibliotecario.py). |
| Reservas | [reservas.py](../backend/app/services/reservas.py) | [estudiante.py](../backend/app/views/estudiante.py), [bibliotecario.py](../backend/app/views/bibliotecario.py). |
| Préstamos y devoluciones | [prestamos.py](../backend/app/services/prestamos.py) | [bibliotecario.py](../backend/app/views/bibliotecario.py). |
| Inventario | [inventario.py](../backend/app/services/inventario.py) | [bibliotecario.py](../backend/app/views/bibliotecario.py). |
| Reportes e indicadores | [reportes.py](../backend/app/services/reportes.py) | [bibliotecario.py](../backend/app/views/bibliotecario.py). |

Las consultas particulares del estudiante también se coordinan desde el servicio de usuarios. La tabla identifica las entradas principales de cada dominio, no todas sus colaboraciones.

## Archivos de documentación

| Archivo | Uso |
|---|---|
| [README principal](../README.md) | Presentación, tecnologías, ejecución y acceso a la documentación. |
| [ARQUITECTURA_ACTUAL.md](ARQUITECTURA_ACTUAL.md) | Explicación de MVT, capas, componentes y flujos. |
| [MAPA_DE_ARCHIVOS.md](MAPA_DE_ARCHIVOS.md) | Árbol y orientación para leer el código. |
| [diagramas/](diagramas/) | Cuatro vistas C4, cada una con imagen SVG y fuente Mermaid .mmd. |

## Recursos locales

- **.venv/**: entorno Python existente.
- **env/**: recursos y pesos de los modelos faciales.
- **rostros/**: fotografías privadas; no es una carpeta de imágenes públicas.
- **database/**: SQL de referencia.
- **frontend/static/img/**: imágenes públicas utilizadas en la interfaz.

Los archivos locales ajenos a la ejecución, si aparecen en el árbol, se conservan como tales; no constituyen módulos de la arquitectura.
