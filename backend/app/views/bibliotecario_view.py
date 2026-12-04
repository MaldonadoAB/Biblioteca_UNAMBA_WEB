from django.contrib.auth import login
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from app.services import panel_service
from app.services.desarrollo_service import comprobar_acceso, es_local, obtener_operador_desarrollo
from app.views.panel_comun import bibliotecario_required


@never_cache
@require_GET
@bibliotecario_required
def panel(request):
    return render(request, 'bibliotecario/panel.html', {'modulo': 'inicio', 'titulo': 'Vista general', **panel_service.resumen()})


def _iniciar_sesion_desarrollo(request, operador):
    login(request, operador, backend='app.backends.UsuarioBackend')
    request.session['bibliotecario_desarrollo'] = True
    request.session.set_expiry(3600)
    return redirect('bib_inicio')


@never_cache
@require_POST
def abrir_panel_desarrollo(request):
    if not es_local(request):
        raise Http404
    operador, _ = obtener_operador_desarrollo()
    return _iniciar_sesion_desarrollo(request, operador)


@never_cache
@require_http_methods(['GET', 'POST'])
def acceso_desarrollo(request, token):
    if not es_local(request):
        raise Http404
    try:
        operador = comprobar_acceso(token, consumir=request.method == 'POST')
    except ValidationError:
        return render(request, 'bibliotecario/acceso_desarrollo.html', {'vencido': True}, status=410)
    if request.method == 'POST':
        return _iniciar_sesion_desarrollo(request, operador)
    response = render(request, 'bibliotecario/acceso_desarrollo.html')
    response['Referrer-Policy'] = 'no-referrer'
    return response
