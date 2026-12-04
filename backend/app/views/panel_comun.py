from functools import wraps
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.views.decorators.cache import never_cache
from app.decorators import usuario_required
from app.services.desarrollo_service import es_local


def bibliotecario_required(view):
    @usuario_required(rol='BIBLIOTECARIO')
    @wraps(view)
    def protegida(request, *args, **kwargs):
        if request.session.get('bibliotecario_desarrollo') and not es_local(request):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return never_cache(protegida)


def paginar(request, queryset):
    filtros = request.GET.copy()
    filtros.pop('pagina', None)
    return {'pagina': Paginator(queryset, 20).get_page(request.GET.get('pagina')),
            'filtros_url': filtros.urlencode()}
