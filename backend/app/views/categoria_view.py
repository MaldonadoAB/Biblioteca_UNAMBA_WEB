from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_GET, require_http_methods
from app.forms.categoria_form import CategoriaForm
from app.models import Categoria
from app.services.categoria_service import guardar_categoria, estado_categoria
from app.views.panel_comun import bibliotecario_required, paginar


@require_GET
@bibliotecario_required
def categorias(request):
    qs = Categoria.objects.order_by('nombre')
    if request.GET.get('q'):
        qs = qs.filter(nombre__icontains=request.GET['q'])
    if request.GET.get('estado') in ('1', '0'):
        qs = qs.filter(estado=request.GET['estado'] == '1')
    return render(request, 'bibliotecario/categorias.html', {'modulo': 'categorias', 'titulo': 'Categorías', **paginar(request, qs)})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def categoria_form(request, pk=None):
    objeto = get_object_or_404(Categoria, pk=pk) if pk else None
    form = CategoriaForm(request.POST if request.method == 'POST' else None, instance=objeto)
    if request.method == 'POST' and form.is_valid():
        try:
            guardar_categoria(form.cleaned_data, request.user, pk)
            messages.success(request, 'Categoría guardada.')
            return redirect('bib_categorias')
        except (ValidationError, IntegrityError) as exc:
            form.add_error(None, exc if isinstance(exc, ValidationError) else 'La categoría ya existe.')
    return render(request, 'bibliotecario/formulario.html', {'modulo': 'categorias', 'titulo': 'Editar categoría' if pk else 'Nueva categoría', 'form': form, 'volver': 'bib_categorias'})


@require_POST
@bibliotecario_required
def categoria_estado(request, pk):
    get_object_or_404(Categoria, pk=pk)
    estado_categoria(pk, request.POST.get('activo') == '1', request.user)
    messages.success(request, 'Estado actualizado.')
    return redirect('bib_categorias')
