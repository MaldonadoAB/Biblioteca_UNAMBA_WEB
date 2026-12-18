from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from app.models import Categoria, Libro
from app.seguridad import es_local
from app.services.libros import catalogo_estudiante, recomendaciones_visibles
from app.views.bibliotecario import respuesta_portada


@never_cache
@require_GET
def inicio(request):
    recomendaciones = recomendaciones_visibles()

    libros_recomendados = catalogo_estudiante({}).filter(
        pk__in=recomendaciones.values('id_libro_id')
    ).order_by(
        'recomendacion_inicio__posicion',
        'recomendacion_inicio__id_recomendacion'
    )

    return render(request, 'public/inicio.html', {
        'mostrar_panel_bibliotecario': es_local(request),
        'libros_recomendados': libros_recomendados,
    })


@never_cache
@require_GET
def catalogo_publico(request):
    filtros = {
        k: request.GET.get(k, '')
        for k in ('q', 'categoria', 'disponibilidad')
    }

    libros = catalogo_estudiante(filtros).order_by(
        'titulo', 'pk'
    )

    pagina = Paginator(libros, 8).get_page(
        request.GET.get('page')
    )

    return render(request, 'public/catalogo.html', {
        'pagina': pagina,
        'filtros': filtros,
        'categorias': Categoria.objects.filter(
            estado=True
        ).order_by('nombre'),
        'mostrar_panel_bibliotecario': es_local(request), 
    })


@never_cache
@require_GET
def detalle_libro_publico(request, pk):
    libro = get_object_or_404(
        catalogo_estudiante({}),
        pk=pk
    )

    return render(request, 'public/catalogo.html', {
        'libro': libro,
        'mostrar_panel_bibliotecario': es_local(request),
    })


@require_GET
def portada_publica(request, pk):
    libro = get_object_or_404(
        Libro.objects.filter(
            estado=True
        ).only('imagen_portada'),
        pk=pk
    )

    return respuesta_portada(libro)
