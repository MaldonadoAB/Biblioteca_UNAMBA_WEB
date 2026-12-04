from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST
from app.forms.panel_form import EstadoUsuarioForm
from app.models import EscuelaProfesional
from app.services import panel_service
from app.services.estudiante_service import estado_estudiante
from app.views.panel_comun import bibliotecario_required, paginar


@require_GET
@bibliotecario_required
def usuarios(request):
    return render(request, 'bibliotecario/usuarios.html', {'modulo': 'usuarios', 'titulo': 'Estudiantes',
        'escuelas': EscuelaProfesional.objects.order_by('nombre'), **paginar(request, panel_service.estudiantes(request.GET))})


@require_GET
@bibliotecario_required
def detalle_usuario(request, pk):
    alumno = get_object_or_404(panel_service.estudiantes({}), pk=pk)
    return render(request, 'bibliotecario/detalle_usuario.html', {'modulo': 'usuarios', 'titulo': 'Historial del estudiante', 'alumno': alumno,
        'reservas': panel_service.reservas({}).filter(id_usuario=alumno)[:100],
        'prestamos': panel_service.prestamos({}).filter(id_reserva__id_usuario=alumno)[:100]})


@require_POST
@bibliotecario_required
def usuario_estado(request, pk):
    get_object_or_404(panel_service.estudiantes({}), pk=pk)
    form = EstadoUsuarioForm(request.POST)
    if form.is_valid():
        estado_estudiante(pk, form.cleaned_data['estado'], request.user)
        messages.success(request, 'Estado de la cuenta actualizado.')
    else:
        messages.error(request, 'Selecciona un estado válido.')
    return redirect('bib_usuario_detalle', pk=pk)
