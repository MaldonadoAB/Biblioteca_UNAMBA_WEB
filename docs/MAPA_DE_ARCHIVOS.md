# Mapa real del proyecto

Revisado el 4 de diciembre de 2026. Este mapa refleja el árbol presente en el repositorio inspeccionado y reemplaza el mapa de la reorganización anterior.

```text
Biblioteca_UNAMBA_WEB/
├── backend/
│   ├── config/                 Settings y URLconf raíz
│   ├── app/
│   │   ├── models/             11 modelos de negocio
│   │   ├── views/              Vistas MVT
│   │   ├── urls/               URLs públicas, estudiante y bibliotecario
│   │   ├── services/           Reglas de negocio y coordinación
│   │   ├── forms/              Formularios Django
│   │   ├── reconocimiento_facial/ OpenCV, DeepFace, vitalidad y archivos
│   │   ├── management/commands/ Comandos operativos
│   │   ├── migrations/         Paquete de migraciones de app
│   │   └── tests/              Cinco módulos de pruebas
│   ├── tools/                  Demo facial de escritorio
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── templates/              Plantillas Django, 46 HTML
│   └── static/                 CSS, JavaScript e imágenes
├── database/biblioteca.sql     SQL de esquema legado
├── docs/                       Documentación y referencias
├── media/                      Archivos locales/subidas
├── rostros/                    Carpeta configurada para rostros privados
├── .env.example                Ejemplo de variables
└── README.md                   Guía raíz que también debe alinearse
```

## Puntos de entrada y dependencias

- `backend/config/urls.py` incluye tres módulos de rutas en `backend/app/urls/`; por tanto, no es un único archivo con todas las rutas definidas directamente.
- `backend/config/settings.py` carga `.env` desde la raíz con `python-dotenv`. La conexión MySQL usa `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` y `DB_PORT`.
- `frontend/templates/` contiene plantillas con sintaxis Django (`extends`, `include`, etiquetas `url`, campos y contextos). No es un frontend estático independiente.
- `backend/app/reconocimiento_facial/` es código Python importado dentro del proceso Django. No se encontró una aplicación FastAPI ni un cliente HTTP de servicio facial.
- No existe `docker-compose.yml` en la raíz inspeccionada.

La antigua carpeta indicada como entorno `env/` no debe recrearse por seguir apareciendo en documentos históricos. Se encontraron las carpetas `env/` y `.venv/`; antes de instalar dependencias, verificar cuál es el entorno activo. No mover ni borrar ninguna de ellas como parte de una futura mejora.

## Documentación

- [Arquitectura actual](ARQUITECTURA_ACTUAL.md)
- [Informe de auditoría y plan de mejora](INFORME_AUDITORIA_Y_MEJORAS.md)
- [Referencia de página principal](referencias/README.md)
