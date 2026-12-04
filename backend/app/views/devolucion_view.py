from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods
from app.forms.devolucion_form import DevolucionForm
from app.models import Devolucion, Prestamo
from app.services.devolucion_service import registrar_devolucion
from app.views.panel_comun import bibliotecario_required, paginar


@require_GET
@bibliotecario_required
def devoluciones(request):
    qs = Devolucion.objects.select_related('id_prestamo__id_reserva__id_usuario', 'id_prestamo__id_reserva__id_ejemplar__id_libro').defer(
        'id_prestamo__id_reserva__id_usuario__password', 'id_prestamo__id_reserva__id_usuario__foto_registro', 'id_prestamo__id_reserva__id_ejemplar__id_libro__imagen_portada')
    q = request.GET.get('q', '')
    if q:
        qs = qs.filter(Q(id_prestamo__id_reserva__id_usuario__codigo_estudiante__icontains=q) | Q(id_prestamo__id_reserva__id_ejemplar__id_libro__titulo__icontains=q))
    return render(request, 'bibliotecario/devoluciones.html', {'modulo': 'devoluciones', 'titulo': 'Devoluciones', **paginar(request, qs.order_by('-fecha_devolucion', '-pk'))})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def devolver(request, pk):
    prestamo = get_object_or_404(Prestamo.objects.select_related('id_reserva__id_ejemplar__id_libro').defer('id_reserva__id_ejemplar__id_libro__imagen_portada'), pk=pk)
    form = DevolucionForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            registrar_devolucion(pk, operador=request.user, **form.cleaned_data)
            messages.success(request, 'Devolución registrada. El inventario se actualizó.')
            return redirect('bib_devoluciones')
        except ValidationError as exc:
            form.add_error(None, exc)
    return render(request, 'bibliotecario/formulario.html', {'modulo': 'devoluciones', 'titulo': f'Devolver: {prestamo.id_reserva.id_ejemplar.id_libro.titulo}', 'form': form, 'volver': 'bib_prestamos'})
