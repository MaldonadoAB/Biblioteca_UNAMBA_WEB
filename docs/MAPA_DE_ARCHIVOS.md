# Mapa de archivos reorganizados

| Antes | Ahora |
|---|---|
| `app/models/` | `backend/app/models/` |
| `app/views/` | `backend/app/views/` |
| `app/services/` | `backend/app/services/` |
| `app/forms/` | `backend/app/forms/` |
| `app/management/` | `backend/app/management/` |
| `app/migrations/` | `backend/app/migrations/` |
| `app/tests/` | `backend/app/tests/` |
| `app/backend/reconocimiento_facial/` | `backend/app/reconocimiento_facial/` |
| `config/` | `backend/config/` |
| `manage.py` | `backend/manage.py` |
| `requirements.txt` | `backend/requirements.txt` |
| `app/templates/` | `frontend/templates/` |
| `app/static/css/` | `frontend/static/css/` (por área) |
| `app/static/js/` | `frontend/static/js/` (por área) |
| `app/static/img/` | `frontend/static/img/` (por tipo) |
| `biblioteca.sql` | `database/biblioteca.sql` |
| entorno virtual anterior | recrear en `env/` |

No se cambiaron nombres de modelos ni de campos, ni se ejecutaron migraciones o SQL.
