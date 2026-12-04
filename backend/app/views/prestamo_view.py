import logging
from django.core.exceptions import ValidationError
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_POST
from app.forms.prestamo_form import PrestamoForm
from app.models import Prestamo, Reserva
from app.services import panel_service
from app.services.prestamo_service import validar_recojo
from app.views.panel_comun import bibliotecario_required, paginar

logger = logging.getLogger(__name__)


@require_GET
@bibliotecario_required
def prestamos(request):
    return render(request, 'bibliotecario/prestamos.html', {'modulo': 'prestamos', 'titulo': 'Préstamos', 'estados': Prestamo.ESTADOS, 'buscar_placeholder': 'Código, estudiante o libro', **paginar(request, panel_service.prestamos(request.GET))})


@require_GET
@bibliotecario_required
def recojo(request, pk):
    reserva = get_object_or_404(panel_service.reservas({}), pk=pk)
    valida = reserva.estado == 'PENDIENTE' and reserva.fecha_limite_recojo > timezone.now()
    return render(request, 'bibliotecario/recojo.html', {'modulo': 'prestamos', 'titulo': 'Atender reserva', 'reserva': reserva, 'valida': valida, 'form': PrestamoForm()})


@sensitive_post_parameters('foto', 'captura_token')
@require_POST
@bibliotecario_required
def confirmar_recojo(request, pk):
    if int(request.META.get('CONTENT_LENGTH') or 0) > 900_000:
        return JsonResponse({'mensaje': 'La captura es demasiado grande.'}, status=413)
    form = PrestamoForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'mensaje': ' '.join(str(error) for errores in form.errors.values() for error in errores)}, status=400)
    try:
        prestamo = validar_recojo(pk, request.user, **form.cleaned_data, foto=request.POST.get('foto', ''),
            captura_token=request.POST.get('captura_token', ''), consentimiento=request.POST.get('consentimiento') == 'true')
        if prestamo is None:
            return JsonResponse({'mensaje': 'El rostro no coincide. No se registró el préstamo.'}, status=400)
        return JsonResponse({'mensaje': 'Identidad confirmada. Préstamo registrado.', 'prestamo': prestamo.pk})
    except ValidationError as exc:
        return JsonResponse({'mensaje': ' '.join(exc.messages)}, status=429 if getattr(exc, 'code', None) == 'en_curso' else 400)
    except Reserva.DoesNotExist as exc:
        raise Http404 from exc
    except Exception:
        logger.exception('No se pudo atender la reserva.')
        return JsonResponse({'mensaje': 'No se completó la operación. Consulta el listado antes de volver a intentar.'}, status=503)
