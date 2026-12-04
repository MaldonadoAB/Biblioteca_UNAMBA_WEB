from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef, Subquery
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods,
)
from django.views.decorators.debug import sensitive_post_parameters

from app.decorators import usuario_required
from app.forms.historial_form import HistorialForm
from app.forms.usuario_form import (
    CambioPasswordForm,
    ActualizarFotoForm,
)
from app.models import Devolucion, Prestamo
from app.services import estudiante_service as estudiantes
from app.views.panel_comun import paginar


def presentar(request, plantilla, **contexto):
    return render(request, 'estudiante/' + plantilla, {
        'avisos': estudiantes.avisos_estudiante(request.user),
        **contexto,
    })


@never_cache
@require_GET
@usuario_required
def mi_cuenta(request):
    if request.user.rol == 'BIBLIOTECARIO':
        return redirect('bib_inicio')

    estudiantes.exigir_estudiante(request.user)

    return presentar(
        request,
        'panel.html',
        modulo='inicio',
        titulo='Tu biblioteca',
        **estudiantes.resumen_estudiante(request.user)
    )


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def reservas(request):
    return presentar(
        request,
        'reservas.html',
        modulo='reservas',
        titulo='Mis reservas',
        estados=[
            ('', 'Todas'),
            ('PENDIENTE', 'Pendientes'),
            ('ATENDIDA', 'Recogidas'),
            ('CANCELADA', 'Canceladas'),
            ('VENCIDA', 'Vencidas'),
        ],
        **paginar(
            request,
            estudiantes.mis_reservas(request.user, request.GET).annotate(
                tiene_prestamo=Exists(
                    Prestamo.objects.filter(id_reserva_id=OuterRef('pk'))
                )
            )
        )
    )


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def detalle_reserva(request, pk):
    reserva = get_object_or_404(
        estudiantes.mis_reservas(request.user),
        pk=pk
    )

    prestamo = estudiantes.mis_prestamos(
        request.user
    ).filter(id_reserva=reserva).first()

    return presentar(
        request,
        'detalle_reserva.html',
        modulo='reservas',
        titulo='Tu reserva',
        reserva=reserva,
        prestamo=prestamo
    )


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def prestamos(request):
    prestamos_estudiante = estudiantes.mis_prestamos(request.user).annotate(
        fecha_devolucion=Subquery(
            Devolucion.objects.filter(id_prestamo_id=OuterRef('pk'))
            .values('fecha_devolucion')[:1]
        )
    )
    contexto = paginar(
        request,
        prestamos_estudiante
    )

    return presentar(
        request,
        'prestamos.html',
        modulo='prestamos',
        titulo='Mis préstamos',
        **contexto
    )


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def historial(request):
    form = HistorialForm(request.GET)

    contexto = paginar(
        request,
        estudiantes.historial_estudiante(
            request.user,
            **form.cleaned_data
        )
    ) if form.is_valid() else {}

    return presentar(
        request,
        'historial.html',
        modulo='historial',
        titulo='Mi historial',
        form=form,
        **contexto
    )


@sensitive_post_parameters(
    'old_password',
    'new_password1',
    'new_password2'
)
@never_cache
@require_http_methods(['GET', 'POST'])
@usuario_required(rol='ESTUDIANTE')
def perfil(request):
    form = CambioPasswordForm(
        request.user,
        request.POST if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():
        try:
            usuario = estudiantes.cambiar_password(
                request.user,
                request.POST
            )

            update_session_auth_hash(request, usuario)
            request.user = usuario

            messages.success(
                request,
                'Contraseña actualizada. Tu sesión sigue abierta.'
            )

            return redirect('est_perfil')

        except ValidationError as exc:
            form.add_error(None, exc)

    return presentar(
        request,
        'perfil.html',
        modulo='perfil',
        titulo='Mi perfil',
        form=form,
        foto_form=ActualizarFotoForm()
    )


@sensitive_post_parameters(
    'password',
    'foto_registro',
    'captura_token'
)
@never_cache
@require_POST
@usuario_required(rol='ESTUDIANTE')
def actualizar_foto(request):
    form = ActualizarFotoForm(request.POST)

    if not form.is_valid():
        return JsonResponse({
            'ok': False,
            'mensaje': ' '.join(
                str(error)
                for errores in form.errors.values()
                for error in errores
            ),
        }, status=400)

    try:
        usuario = estudiantes.actualizar_fotografia(
            request.user,
            form.cleaned_data
        )

        request.user = usuario

    except ValidationError as exc:
        return JsonResponse({
            'ok': False,
            'mensaje': ' '.join(exc.messages),
        }, status=400)

    return JsonResponse({
        'ok': True,
        'mensaje': 'Tu fotografía facial se actualizó correctamente.',
    })
