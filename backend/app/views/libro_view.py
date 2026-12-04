from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from app.forms.libro_form import LibroForm
from app.models import Categoria, EscuelaProfesional, Libro
from app.services import libro_service, panel_service
from app.views.panel_comun import bibliotecario_required, paginar
from app.decorators import usuario_required
from app.views.estudiante_view import presentar


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def catalogo(request):
    return presentar(request, 'catalogo.html', modulo='catalogo', titulo='Encuentra tu próxima lectura',
        categorias=Categoria.objects.filter(estado=True).order_by('nombre'),
        escuelas=EscuelaProfesional.objects.filter(estado=True).order_by('nombre'),
        **paginar(request, libro_service.catalogo_estudiante(request.GET)))


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def detalle_estudiante(request, pk):
    libro = get_object_or_404(libro_service.catalogo_estudiante({}), pk=pk)
    return presentar(request, 'detalle_libro.html', modulo='catalogo', titulo='Un libro, muchas posibilidades', libro=libro)


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def portada_estudiante(request, pk):
    libro = get_object_or_404(Libro.objects.filter(
        Q(estado=True) | Q(ejemplar__reserva__id_usuario=request.user)).distinct().only('imagen_portada'), pk=pk)
    return respuesta_portada(libro)


def respuesta_portada(libro):
    if not libro.imagen_portada:
        raise Http404
    foto = bytes(libro.imagen_portada)
    if not foto.startswith((b'\xff\xd8', b'\x89PNG')):
        raise Http404
    response = HttpResponse(foto, content_type='image/png' if foto.startswith(b'\x89PNG') else 'image/jpeg')
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@require_GET
@bibliotecario_required
def libros(request):
    return render(request, 'bibliotecario/libros.html', {
        'modulo': 'libros', 'titulo': 'Libros', **paginar(request, panel_service.libros(request.GET)),
        'categorias': Categoria.objects.order_by('nombre'), 'escuelas': EscuelaProfesional.objects.filter(estado=True).order_by('nombre')})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def libro_form(request, pk=None):
    objeto = get_object_or_404(Libro, pk=pk) if pk else None
    form = LibroForm(request.POST if request.method == 'POST' else None, request.FILES or None, instance=objeto)
    if request.method == 'POST' and form.is_valid():
        try:
            libro = libro_service.guardar_libro(form.cleaned_data, request.user, pk)
            messages.success(request, 'Libro guardado correctamente.')
            return redirect('bib_libro_detalle', pk=libro.pk)
        except (ValidationError, IntegrityError) as exc:
            form.add_error(None, exc if isinstance(exc, ValidationError) else 'El ISBN o código de inventario ya existe.')
    return render(request, 'bibliotecario/formulario.html', {'modulo': 'libros', 'titulo': 'Editar libro' if pk else 'Nuevo libro', 'form': form, 'volver': 'bib_libros'})


@require_GET
@bibliotecario_required
def libro_detalle(request, pk):
    libro = get_object_or_404(panel_service.libros({}), pk=pk)
    return render(request, 'bibliotecario/detalle_libro.html', {'modulo': 'libros', 'titulo': libro.titulo, 'libro': libro, 'ejemplares': libro.ejemplar_set.order_by('codigo_inventario')})


@require_POST
@bibliotecario_required
def libro_estado(request, pk):
    get_object_or_404(Libro, pk=pk)
    libro_service.estado_libro(pk, request.POST.get('activo') == '1', request.user)
    messages.success(request, 'Estado del libro actualizado.')
    return redirect('bib_libros')


@require_GET
@bibliotecario_required
def portada(request, pk):
    libro = get_object_or_404(Libro.objects.only('imagen_portada'), pk=pk)
    return respuesta_portada(libro)
