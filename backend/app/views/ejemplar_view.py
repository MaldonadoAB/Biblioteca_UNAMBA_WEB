from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods
from app.forms.ejemplar_form import AltaEjemplaresForm, EjemplarForm
from app.models import Ejemplar
from app.services import inventario_service, panel_service
from app.views.panel_comun import bibliotecario_required, paginar


@require_GET
@bibliotecario_required
def ejemplares(request):
    return render(request, 'bibliotecario/ejemplares.html', {'modulo': 'ejemplares', 'titulo': 'Ejemplares', 'estados': Ejemplar.ESTADOS, **paginar(request, panel_service.ejemplares(request.GET))})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def ejemplar_form(request, pk=None):
    objeto = get_object_or_404(Ejemplar, pk=pk) if pk else None
    form = (EjemplarForm(request.POST if request.method == 'POST' else None, instance=objeto)
            if pk else AltaEjemplaresForm(request.POST if request.method == 'POST' else None))
    if request.method == 'POST' and form.is_valid():
        try:
            if pk:
                inventario_service.editar_ejemplar(pk, form.cleaned_data['ubicacion'], form.cleaned_data['estado'], request.user)
            else:
                inventario_service.agregar_ejemplares(form.cleaned_data['libro'].pk, form.cleaned_data['cantidad'], form.cleaned_data['ubicacion'], request.user)
            messages.success(request, 'Ejemplares actualizados.')
            return redirect('bib_ejemplares')
        except (ValidationError, IntegrityError) as exc:
            form.add_error(None, exc if isinstance(exc, ValidationError) else 'No se pudo generar un código único. Inténtalo de nuevo.')
    return render(request, 'bibliotecario/formulario.html', {'modulo': 'ejemplares', 'titulo': 'Editar ejemplar' if pk else 'Agregar ejemplares', 'form': form, 'volver': 'bib_ejemplares'})
