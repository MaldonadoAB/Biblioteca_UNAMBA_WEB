import logging

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from app.decorators import usuario_required
from app.forms.reserva_form import ReservaForm
from app.models import Reserva, Usuario
from app.services import panel_service, reserva_service
from app.views.panel_comun import bibliotecario_required, paginar
from app.services.libro_service import catalogo_estudiante
from app.services.estudiante_service import mis_reservas
from app.views.estudiante_view import presentar

logger = logging.getLogger(__name__)


@never_cache
@require_GET
@usuario_required(rol='ESTUDIANTE')
def preparar_reserva(request, pk):
    libro = get_object_or_404(catalogo_estudiante({}), pk=pk)
    bloqueo = ''
    try:
        reserva_service.validar_restricciones(request.user, pk)
        if not libro.disponibles:
            bloqueo = 'Por ahora no quedan ejemplares disponibles.'
        elif not request.user.foto_registro:
            bloqueo = 'Tu cuenta no tiene fotografía registrada. Contacta a la biblioteca.'
    except ValidationError as exc:
        bloqueo = ' '.join(exc.messages)
    return presentar(request, 'reservar.html', modulo='catalogo', titulo='Reserva tu libro', libro=libro, bloqueo=bloqueo)


@sensitive_post_parameters('foto', 'captura_token')
@never_cache
@require_POST
@usuario_required(rol='ESTUDIANTE')
def verificar_reserva(request, pk):
    if int(request.META.get('CONTENT_LENGTH') or 0) > 900_000:
        return JsonResponse({'mensaje': 'La fotografía es demasiado grande.'}, status=413)
    try:
        certificado = reserva_service.verificar_reserva_estudiante(request.user, pk,
            request.POST.get('foto', ''), request.POST.get('captura_token', ''),
            request.POST.get('consentimiento') == 'true', request.session.session_key)
        return JsonResponse({'mensaje': 'Identidad confirmada. Ya puedes confirmar tu reserva.', 'certificado': certificado})
    except ValidationError as exc:
        return JsonResponse({'mensaje': ' '.join(exc.messages)}, status=429 if getattr(exc, 'code', None) == 'en_curso' else 400)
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
    try:
        if len(certificado) > 1024:
            raise ValidationError('La verificación no es válida. Repite la captura.')
        reserva = reserva_service.confirmar_reserva_estudiante(request.user, pk, certificado, request.session.session_key)
        messages.success(request, '¡Reserva confirmada! Recoge tu libro dentro de 24 horas.')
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
        reserva_service.cerrar_reserva(pk, request.user)
        messages.success(request, 'Reserva cerrada. El ejemplar volvió a estar disponible.')
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
    return redirect('est_reservas')


@never_cache
@require_POST
@usuario_required(rol='ESTUDIANTE')
def actualizar_mis_vencimientos(request):
    vencidas = list(mis_reservas(request.user).filter(estado='PENDIENTE',
        fecha_limite_recojo__lte=timezone.now()).values_list('pk', flat=True)[:30])
    liberadas = 0
    for pk in vencidas:
        try:
            reserva_service.cerrar_reserva(pk, request.user, vencida=True)
            liberadas += 1
        except (ValidationError, Reserva.DoesNotExist):
            continue
    return JsonResponse({'liberadas': liberadas})


@require_GET
@bibliotecario_required
def reservas(request):
    return render(request, 'bibliotecario/reservas.html', {'modulo': 'reservas', 'titulo': 'Reservas', 'estados': Reserva.ESTADOS, 'buscar_placeholder': 'Código, estudiante o libro', **paginar(request, panel_service.reservas(request.GET))})


@require_http_methods(['GET', 'POST'])
@bibliotecario_required
def nueva_reserva(request):
    form = ReservaForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            reserva_service.registrar_reserva(**form.cleaned_data, operador=request.user)
            messages.success(request, 'Reserva registrada. El ejemplar quedó apartado.')
            return redirect('bib_reservas')
        except ValidationError as exc:
            form.add_error(None, exc)
    return render(request, 'bibliotecario/formulario.html', {'modulo': 'reservas', 'titulo': 'Nueva reserva', 'form': form, 'volver': 'bib_reservas'})


@require_POST
@bibliotecario_required
def cancelar_reserva(request, pk):
    get_object_or_404(Reserva, pk=pk)
    try:
        reserva_service.cerrar_reserva(pk, request.user, vencida=request.POST.get('accion') == 'vencer')
        messages.success(request, 'Reserva cerrada y disponibilidad actualizada.')
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
    return redirect('bib_reservas')
