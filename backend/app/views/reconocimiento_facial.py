import logging

from django.core.exceptions import RequestDataTooBig, ValidationError
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from app.reconocimiento_facial.validacion_captura import evaluar_captura, verificar_usuario
from app.seguridad import usuario_required
from app.models import Usuario


# Solicitudes de captura y comparacion facial

logger = logging.getLogger(__name__)


@sensitive_post_parameters('foto', 'estado')
@never_cache
@require_POST
def validar_fotograma(request):
    # CsrfViewMiddleware también protege las solicitudes de la cámara.
    try:
        if int(request.META.get('CONTENT_LENGTH') or 0) > 900_000:
            raise RequestDataTooBig
        consentimiento_previo = isinstance(request.user, Usuario) and request.user.is_active
        if not consentimiento_previo and request.POST.get('consentimiento') != 'true':
            raise ValidationError('Acepta el consentimiento antes de activar la cámara.')
        return JsonResponse(evaluar_captura(
            request.POST.get('foto', ''), request.POST.get('estado', '')
        ))
    except RequestDataTooBig:
        return JsonResponse({'valida': False,
                'estado': '',
                'mensaje': 'La imagen es demasiado grande.'},
            status=413)
    except ValidationError as exc:
        return JsonResponse({'valida': False, 'estado': '', 'mensaje': ' '.join(exc.messages),
                             'rostros': (exc.params or {}).get('rostros', [])})
    except Exception:
        logger.exception('No se pudo procesar el fotograma con OpenCV.')
        return JsonResponse({'valida': False,
                'estado': '',
                'mensaje': 'La cámara no se pudo validar. Inténtalo de nuevo.'},
            status=503)


@sensitive_post_parameters('foto', 'captura_token')
@never_cache
@require_POST
@usuario_required
def probar_reserva(request):
    """Demo de comparación 1:1; no escribe reservas ni validaciones en MySQL."""
    try:
        if int(request.META.get('CONTENT_LENGTH') or 0) > 900_000:
            raise RequestDataTooBig
        coincide = verificar_usuario(
            request.user,
            request.POST.get('foto', ''), request.POST.get('captura_token', ''),
            True,  # Cuenta autenticada: consentimiento aceptado durante el registro.
        )
        return JsonResponse({
            'coincide': coincide,
            'mensaje': 'Identidad confirmada.' if coincide else 'El rostro no coincide. Inténtalo de nuevo.',
        })
    except ValidationError as exc:
        estado_http = 429 if getattr(exc, 'code', None) == 'en_curso' else 400
        return JsonResponse({'coincide': False, 'mensaje': ' '.join(exc.messages)}, status=estado_http)
    except RequestDataTooBig:
        return JsonResponse({'coincide': False, 'mensaje': 'La foto es demasiado grande.'}, status=413)
    except Exception:
        # Los detalles técnicos quedan en el servidor, nunca en la interfaz.
        logger.exception('Falló la comparación facial de prueba.')
        return JsonResponse({'coincide': False,
                'mensaje': 'No pudimos comparar el rostro. Vuelve a intentarlo.'},
            status=503)
