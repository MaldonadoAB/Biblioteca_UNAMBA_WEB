from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

from app.models import Usuario


def usuario_required(view=None, *, rol=None):
    """Reservar vistas de negocio a Usuario; no admitir auth.User del admin."""
    def decorate(func):
        @wraps(func)
        def wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not isinstance(user, Usuario) or not user.is_active:
                raise PermissionDenied
            if rol is not None and user.rol != rol:
                raise PermissionDenied
            return func(request, *args, **kwargs)
        return wrapped
    return decorate(view) if view is not None else decorate
