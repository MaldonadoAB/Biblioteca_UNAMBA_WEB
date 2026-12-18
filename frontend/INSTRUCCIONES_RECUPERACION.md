# Recuperación de contraseña — Biblioteca UNAMBA

Este paquete agrega archivos independientes para no reemplazar las modificaciones que ya hiciste. No requiere cambios SQL ni pip install. Usa las funciones de recuperación de Django y el modelo de negocio Usuario existente.

## 1. Copiar las carpetas

Extrae el ZIP y copia las carpetas backend y frontend a la raíz de Biblioteca_UNAMBA_WEB_FINAL. Solo se agregan archivos nuevos.

## 2. Agregar la ruta

Abre backend/config/urls.py. Cambia:

```python
from django.urls import path
```

por:

```python
from django.urls import include, path
```

Agrega al inicio de urlpatterns, junto a login y registro:

```python
path('recuperar/', include('app.recuperacion_urls')),
```

Conserva todas las demás rutas, incluida la de registrar bibliotecarios.

## 3. Enlazar desde el login

Abre frontend/templates/usuario/acceso.html. Busca:

```html
<a class="forgotLink" href="#recuperar">
```

y reemplaza por:

```html
<a class="forgotLink" href="{% url 'password_reset' %}">
```

El bloque antiguo aside con id recuperar ya no se utiliza; puedes retirarlo. No es necesario tocar usuario.js.

## 4. Configurar correo

Al final de backend/config/settings.py agrega estas líneas (os y DEBUG ya están definidos):

```python
# Recuperación para la biblioteca
PASSWORD_RESET_TIMEOUT = 30 * 60
PASSWORD_RESET_PUBLIC_HOST = os.getenv(
    "BIB_RESET_HOST", "127.0.0.1:8000" if DEBUG else ""
)
EMAIL_BACKEND = os.getenv(
    "BIB_EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend" if DEBUG
    else "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = os.getenv("BIB_EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("BIB_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("BIB_EMAIL_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("BIB_EMAIL_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("BIB_EMAIL_TLS", "True").lower() == "true"
EMAIL_TIMEOUT = 15
DEFAULT_FROM_EMAIL = os.getenv("BIB_FROM_EMAIL", EMAIL_HOST_USER or "biblioteca@localhost")
```

Con DEBUG=True y sin valores adicionales, los mensajes aparecerán en la terminal únicamente para solicitudes locales. Esto no envía correo real.

## 5. Probar en local

Con el entorno virtual activado:

```powershell
cd backend
python manage.py check
python manage.py runserver
```

1. Abre http://127.0.0.1:8000/login/.
2. Pulsa ¿Olvidaste tu contraseña?
3. Ingresa el correo de un alumno o bibliotecario activo que tenga una contraseña utilizable.
4. En la terminal verás el mensaje y el enlace. Copia el enlace a tu navegador.
5. Guarda la nueva contraseña. Verifica que permite entrar por el login existente y que el enlace original ya no funciona.
6. Prueba un correo inexistente, una cuenta inactiva y un token inválido. La solicitud no revela si una cuenta existe.

## 6. Activar correo real posteriormente

Configura un servicio SMTP autorizado por la institución o un proveedor que permita envío autenticado. En tu archivo privado .env, agrega los valores reales:

```ini
BIB_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
BIB_EMAIL_HOST=servidor_smtp_autorizado
BIB_EMAIL_PORT=587
BIB_EMAIL_USER=cuenta_remitente
BIB_EMAIL_PASSWORD=credencial_smtp
BIB_EMAIL_TLS=True
BIB_FROM_EMAIL=cuenta_remitente
BIB_RESET_HOST=127.0.0.1:8000
```

Usa el host, puerto y credenciales que proporcione tu servicio. No compartas ni subas .env a Git. Cuando publiques el proyecto, usa DEBUG=False, un dominio HTTPS real en BIB_RESET_HOST (sin protocolo ni ruta), una SECRET_KEY privada fuerte, el remitente SMTP autorizado y una caché compartida para límites de solicitudes. Evita registrar enlaces de restablecimiento en producción y verifica los correos de las cuentas privilegiadas. El envío síncrono puede presentar diferencias de tiempo; para exposición pública, emplea un servicio de correo asíncrono y controles adicionales contra abuso.

El enlace de localhost solo sirve en tu equipo. Para que alguien lo abra desde otro dispositivo, la biblioteca necesita una dirección accesible desde ese dispositivo.

## Comprobación

Se verificó la sintaxis de Python. El entorno de trabajo no contiene Django ni tu servidor MySQL, por lo que falta la prueba funcional en tu instalación real. No se enviaron correos reales.
