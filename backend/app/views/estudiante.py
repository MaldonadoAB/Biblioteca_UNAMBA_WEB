import logging
from zoneinfo import ZoneInfo

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef, Q, Subquery
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from app.forms.historial_form import HistorialForm
from app.forms.reserva_form import ReservaEstudianteForm
from app.forms.usuario_form import ActualizarFotoForm, CambioPasswordForm
from app.models import Categoria, Devolucion, EscuelaProfesional, Libro, Prestamo, Usuario
from app.seguridad import id_filtro_valido, usuario_required
from app.services import libros as servicio_libros, reservas as servicio_reservas, usuarios as servicio_usuarios
from app.services import prestamos as servicio_prestamos
from app.services.libros import catalogo_estudiante
from app.services.usuarios import mis_reservas
from app.views.bibliotecario import paginar, respuesta_portada


# Panel y cuenta del estudiante

def presentar(request, plantilla, **contexto):
    return render(request, 'estudiante/' + plantilla, {
        'avisos': servicio_usuarios.avisos_estudiante(request.user),
        **contexto,
    })


@never_cache
@require_GET
@usuario_required
def mi_cuenta(request):
    if request.user.rol == 'BIBLIOTECARIO':
        return redirect('bib_inicio')

    servicio_usuarios.exigir_estudiante(request.user)

    return presentar(
        request,
        'inicio.html',
        modulo='inicio',
        titulo='Tu biblioteca',
        **servicio_usuarios.resumen_estudiante(request.user)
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
            servicio_usuarios.mis_reservas(request.user, request.GET).annotate(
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
        servicio_usuarios.mis_reservas(request.user),
        pk=pk
    )

    prestamo = servicio_usuarios.mis_prestamos(
        request.user
    ).filter(id_reserva=reserva).first()

    return presentar(
        request,
        'reservas.html',
        modulo='reservas',
        titulo='Tu reserva',
        reserva=reserva,
        prestamo=prestamo
    )


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def prestamos(request):
    prestamos_estudiante = servicio_usuarios.mis_prestamos(request.user).annotate(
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
    reserva_id = request.GET.get('reserva')
    if reserva_id is not None:
        if not id_filtro_valido(reserva_id):
            raise Http404
        operacion = get_object_or_404(
            servicio_usuarios.historial_estudiante(request.user), pk=reserva_id,
        )
        filtros = request.GET.copy()
        filtros.pop('reserva', None)
        prestamo_vencido = bool(
            operacion.prestamo_pk
            and operacion.fecha_vencimiento
            and (operacion.fecha_devolucion or operacion.estado_historial != 'DEVUELTO')
            and operacion.fecha_vencimiento <= (operacion.fecha_devolucion or timezone.now())
        )
        return presentar(
            request, 'historial.html', modulo='historial', titulo='Detalle de la operación',
            operacion_detalle=operacion, filtros_historial=filtros.urlencode(),
            prestamo_vencido=prestamo_vencido,
            condicion_devolucion=dict(Devolucion.CONDICIONES).get(operacion.condicion_devolucion, ''),
        )

    form = HistorialForm(request.GET)

    contexto = paginar(
        request,
        servicio_usuarios.historial_estudiante(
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
            usuario = servicio_usuarios.cambiar_password(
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
        usuario = servicio_usuarios.actualizar_fotografia(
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


# Catalogo del estudiante

@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def catalogo(request):
    return presentar(request, 'catalogo.html', modulo='catalogo', titulo='Encuentra tu próxima lectura',
        categorias=Categoria.objects.filter(estado=True).order_by('nombre'),
        escuelas=EscuelaProfesional.objects.filter(estado=True).order_by('nombre'),
        **paginar(request, servicio_libros.catalogo_estudiante(request.GET)))


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def detalle_estudiante(request, pk):
    libro = get_object_or_404(servicio_libros.catalogo_estudiante({}), pk=pk)
    return presentar(request,
        'catalogo.html',
        modulo='catalogo',
        titulo='Un libro, muchas posibilidades',
        libro=libro)


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def portada_estudiante(request, pk):
    libro = get_object_or_404(Libro.objects.filter(
        Q(estado=True) | Q(ejemplar__reserva__id_usuario=request.user)).distinct().only('imagen_portada'), pk=pk)
    return respuesta_portada(libro)


# Reservas del estudiante

logger = logging.getLogger(__name__)


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def preparar_reserva(request, pk):
    libro = get_object_or_404(catalogo_estudiante({}), pk=pk)
    bloqueo = ''
    try:
        servicio_reservas.validar_restricciones(request.user, pk)
        if not libro.disponibles:
            bloqueo = 'Por ahora no quedan ejemplares disponibles.'
        elif not request.user.foto_registro:
            bloqueo = 'Tu cuenta no tiene fotografía registrada. Contacta a la biblioteca.'
    except ValidationError as exc:
        bloqueo = ' '.join(exc.messages)
    return presentar(request,
        'reservas.html',
        modulo='catalogo',
        titulo='Reserva tu libro',
        libro=libro,
        fecha_reserva=timezone.localdate(timezone=ZoneInfo('America/Lima')),
        form_reserva=ReservaEstudianteForm(),
        bloqueo=bloqueo)



@sensitive_post_parameters('foto', 'captura_token')
@never_cache
@require_POST
@usuario_required(rol='ESTUDIANTE')
def verificar_reserva(request, pk):
    if int(request.META.get('CONTENT_LENGTH') or 0) > 900_000:
        return JsonResponse({'mensaje': 'La fotografía es demasiado grande.'}, status=413)
    form = ReservaEstudianteForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'mensaje': ' '.join(
            str(error) for errores in form.errors.values() for error in errores
        )}, status=400)
    try:
        certificado = servicio_reservas.verificar_reserva_estudiante(request.user, pk,
            request.POST.get('foto', ''), request.POST.get('captura_token', ''),
            True, request.session.session_key, form.cleaned_data['fecha_recojo'])
        return JsonResponse({'mensaje': 'Identidad confirmada. Ya puedes confirmar tu reserva.',
                'certificado': certificado})
    except ValidationError as exc:
        return JsonResponse({'mensaje': ' '.join(exc.messages)},
            status=429 if getattr(exc,
                'code',
                None) == 'en_curso' else 400)
    except Usuario.DoesNotExist:
        return JsonResponse({'mensaje': 'Tu cuenta ya no está activa. Vuelve a iniciar sesión.'}, status=403)
    except Exception:
        logger.exception('No se pudo verificar la identidad para la reserva.')
        return JsonResponse({'mensaje': 'No se pudo verificar tu identidad. Inténtalo nuevamente.'}, status=503)


@sensitive_post_parameters('certificado')
@never_cache
@require_POST
@usuario_required(rol='ESTUDIANTE')
def confirmar_reserva(request, pk):
    certificado = request.POST.get('certificado', '')
    form = ReservaEstudianteForm(request.POST)
    try:
        if not form.is_valid():
            raise ValidationError([
                str(error) for errores in form.errors.values() for error in errores
            ])
        if len(certificado) > 1024:
            raise ValidationError('La verificación no es válida. Repite la captura.')
        reserva = servicio_reservas.confirmar_reserva_estudiante(request.user,
            pk,
            certificado,
            request.session.session_key, form.cleaned_data['fecha_recojo'])
        fecha_recojo = timezone.localtime(
            reserva.fecha_limite_recojo, ZoneInfo('America/Lima'),
        ).strftime('%d/%m/%Y')
        messages.success(request, f'¡Reserva confirmada! Puedes recoger tu libro hasta el {fecha_recojo}.')
        return redirect('est_reserva_detalle', pk=reserva.pk)
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
    return redirect('est_reservar', pk=pk)


@never_cache
@require_POST
@usuario_required(rol='ESTUDIANTE')
def cancelar_mi_reserva(request, pk):
    get_object_or_404(mis_reservas(request.user), pk=pk)
    try:
        servicio_reservas.cerrar_reserva(pk, request.user)
        messages.success(request, 'Reserva cerrada. El ejemplar volvió a estar disponible.')
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
    return redirect('est_reservas')


@never_cache
@require_POST
@usuario_required(rol='ESTUDIANTE')
def actualizar_mis_vencimientos(request):
    liberadas = servicio_reservas.sincronizar_reservas_vencidas(request.user, limite=30)
    servicio_prestamos.sincronizar_prestamos_vencidos(request.user)
    return JsonResponse({'liberadas': liberadas})
