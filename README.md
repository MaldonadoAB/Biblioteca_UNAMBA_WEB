# Biblioteca Inteligente UNAMBA

Proyecto Django modular con MySQL, interfaz HTML/CSS/JavaScript y reconocimiento facial.

## Estructura

```text
Biblioteca_UNAMBA_WEB/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── views/
│   │   ├── services/
│   │   ├── forms/
│   │   ├── urls/                 # rutas públicas, estudiante y bibliotecario
│   │   ├── reconocimiento_facial/
│   │   ├── management/commands/
│   │   ├── migrations/
│   │   ├── tests/
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── backends.py
│   │   └── decorators.py
│   ├── config/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── tools/reconocimiento_facial_demo.py
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── templates/
│   │   ├── bibliotecario/
│   │   ├── estudiante/
│   │   ├── usuario/
│   │   ├── partials/
│   │   ├── base.html
│   │   └── inicio.html
│   └── static/
│       ├── css/{shared,public,usuario,estudiante,bibliotecario}/
│       ├── js/{shared,public,usuario,estudiante,bibliotecario}/
│       └── img/{identidad,campus,libros,iconos}/
├── database/biblioteca.sql
├── docs/
├── env/                         # crear aquí el entorno virtual local
├── media/                       # archivos subidos/locales
├── .env.example
├── .gitignore
└── README.md
```

## Preparación en Windows PowerShell

Ejecuta los comandos desde la carpeta raíz `Biblioteca_UNAMBA_WEB`.

1. Crea el archivo de variables locales:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edita `.env` y coloca la contraseña real de MySQL. No compartas ni subas `.env` a GitHub.

2. Crea el entorno virtual en la carpeta `env`:

   ```powershell
   py -3.11 -m venv env
   .\env\Scripts\Activate.ps1
   ```

3. Instala las dependencias:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r backendequirements.txt
   ```

4. Comprueba la configuración e inicia el servidor:

   ```powershell
   python backend\manage.py check
   python backend\manage.py runserver
   ```

5. Abre `http://127.0.0.1:8000/`.

## Base de datos

- El SQL original se conserva en `database/biblioteca.sql`.
- La conexión se configura mediante las variables `DB_*` del archivo `.env`.
- Antes de importar el SQL, confirma que estás usando la base de datos de desarrollo correcta.
- No se ejecuta automáticamente ningún SQL ni se recrea la base de datos.
- Las migraciones existentes se conservan en `backend/app/migrations/`.

## Rutas Django

`backend/config/urls.py` conecta tres archivos sin cambiar los nombres de ruta:

- `backend/app/urls/public.py`
- `backend/app/urls/estudiante.py`
- `backend/app/urls/bibliotecario.py`

Los nombres usados por las plantillas (`inicio`, `login`, `est_catalogo`, `bib_libros`, etc.) se mantienen.

## Archivos estáticos

Los HTML están en `frontend/templates/`. Los recursos están en `frontend/static/` y se sirven mediante `STATICFILES_DIRS`. Para preparar despliegue, ejecutar:

```powershell
python backend\manage.py collectstatic
```

## Reconocimiento facial

Los módulos de detección, verificación y vitalidad están en `backend/app/reconocimiento_facial/`. La caché de DeepFace se configura dentro de `env/` y no se incluye en el ZIP. DeepFace puede descargar los pesos requeridos la primera vez que se ejecute, por lo que se necesita conexión a Internet en esa etapa.

La demo de cámara de escritorio se ejecuta desde `backend`:

```powershell
Set-Location backend
..\env\Scripts\python.exe -m tools.reconocimiento_facial_demo
```

## Pruebas

Desde la raíz del proyecto:

```powershell
python backend\manage.py test app --verbosity 1
```

Las pruebas de integración pueden requerir dependencias y configuración local. No ejecutes pruebas contra una base de datos de producción.

## Notas de reorganización

- Se conservaron modelos, vistas, servicios, formularios, comandos, migraciones, pruebas y archivos SQL.
- Se actualizaron las importaciones del paquete facial al nuevo directorio.
- Se corrigieron referencias estáticas para las carpetas nuevas y se cambió la referencia de logo `.jpg` inexistente al archivo PNG disponible.
- Se retiró un archivo HTML vacío cuyo nombre era una etiqueta `{% static ... %}` accidental.
- `env/` se incluye como carpeta de destino, pero el entorno virtual no se copia: debe generarse en tu propio Windows con los comandos anteriores.
- La carpeta `.git` no se incluye en este ZIP. Conserva tu copia original del repositorio Git y copia allí los archivos reorganizados si deseas mantener el historial remoto.
