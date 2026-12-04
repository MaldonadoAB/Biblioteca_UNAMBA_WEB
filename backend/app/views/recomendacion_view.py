
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from app.services import recomendacion_service as recomendaciones
from app.views.panel_comun import bibliotecario_required, paginar


@require_GET
@bibliotecario_required
def recomendaciones_panel(request):
    """Panel para administrar los libros recomendados."""

    filtros = {
        'q': request.GET.get('q', ''),
        'estado': request.GET.get('estado', ''),
    }

    qs = recomendaciones.recomendaciones_administracion(
        filtros,
        request.user
    )

    busqueda_libros = request.GET.get('buscar_libro', '').strip()

    libros_disponibles = recomendaciones.libros_para_recomendar(
        {'q': busqueda_libros},
        request.user
    )[:12]

    return render(
        request,
        'bibliotecario/recomendaciones.html',
        {
            'modulo': 'recomendaciones',
            'titulo': 'Libros recomendados',
            **paginar(request, qs),
            'libros_disponibles': libros_disponibles,
            'buscar_libro': busqueda_libros,
        }
    )


@require_POST
@bibliotecario_required
def agregar(request):
    """Agregar un libro a las recomendaciones."""

    try:
        libro_id = int(request.POST.get('libro_id', ''))

        recomendaciones.agregar_recomendacion(
            libro_id,
            request.user
        )

        messages.success(
            request,
            'Libro agregado a las recomendaciones correctamente.'
        )

    except (ValueError, TypeError):
        messages.error(request, 'Selecciona un libro válido.')

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')


@require_POST
@bibliotecario_required
def cambiar_estado(request, pk):
    """Activar o desactivar una recomendación."""

    valor = request.POST.get('activo')

    if valor not in ('0', '1'):
        messages.error(request, 'El estado seleccionado no es válido.')
        return redirect('bib_recomendaciones')

    try:
        recomendaciones.cambiar_estado_recomendacion(
            pk,
            valor == '1',
            request.user
        )

        messages.success(
            request,
            'Estado de la recomendación actualizado.'
        )

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')


@require_POST
@bibliotecario_required
def retirar(request, pk):
    """Retirar una recomendación sin eliminar el libro."""

    try:
        recomendaciones.retirar_recomendacion(
            pk,
            request.user
        )

        messages.success(
            request,
            'Recomendación retirada correctamente.'
        )

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')


@require_POST
@bibliotecario_required
def mover(request, pk):
    """Cambiar la posición de una recomendación."""

    try:
        direccion = int(request.POST.get('direccion', ''))

        recomendaciones.mover_recomendacion(
            pk,
            direccion,
            request.user
        )

        messages.success(
            request,
            'Orden de recomendaciones actualizado.'
        )

    except (ValueError, TypeError):
        messages.error(request, 'La dirección indicada no es válida.')

    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))

    return redirect('bib_recomendaciones')
