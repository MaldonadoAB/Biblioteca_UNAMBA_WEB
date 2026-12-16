from app.reconocimiento_facial.almacenamiento_fotos import leer_rostro
from app.reconocimiento_facial.comparacion_rostros import comparar_fotografias
from app.reconocimiento_facial.deteccion_rostro import analizar_fotografia
from app.reconocimiento_facial.deteccion_rostro import codificar_fotografia
from app.reconocimiento_facial.deteccion_rostro import recortar_rostro
from app.reconocimiento_facial.deteccion_suplantacion import comprobar_vitalidad
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.utils.crypto import constant_time_compare
import base64
import hashlib
import math
import numpy as np
import time


# Validacion de captura y certificados faciales

MUESTRAS_ESTABLE = 2


SEGUNDOS_ESTABLE = 0.15


def verificar_usuario(usuario, foto, captura_token, consentimiento):
    """Comparar la captura con la fotografia registrada."""

    if not usuario.foto_registro:
        raise ValidationError(
            'Tu cuenta no tiene una foto registrada.',
            code='sin_foto'
        )

    llave = f'prueba-facial:{usuario.pk}'

    if not cache.add(llave, True, timeout=45):
        raise ValidationError(
            'Espera unos segundos y vuelve a probar.',
            code='en_curso'
        )

    try:
        registrada = leer_rostro(usuario.foto_registro)

        nueva = validar_captura(
            foto,
            captura_token,
            consentimiento
        )

        resultado = comparar_fotografias(registrada, nueva)

        return bool(resultado['verified'])

    finally:
        cache.delete(llave)


def _leer_estado(estado):
    if not estado or not isinstance(estado, str) or len(estado) > 4096:
        return None

    try:
        return signing.loads(
            estado,
            salt='registro.facial.estabilidad',
            max_age=20
        )

    except signing.BadSignature:
        return None


def evaluar_captura(foto, estado=''):
    """Comprobar la estabilidad para la captura automatica."""

    _, caja, huella = analizar_fotografia(foto)

    ahora = time.time()
    anterior = _leer_estado(estado)
    continua = False

    if anterior and .05 <= ahora - anterior['ultimo'] <= 2:

        referencia = anterior['caja']

        desplazamiento = max(
            abs(caja[i] - referencia[i])
            for i in (0, 1)
        )

        escala = max(
            abs(caja[i] - referencia[i])
            for i in (2, 3)
        )

        previa = np.frombuffer(
            base64.b64decode(anterior['huella']),
            dtype=np.uint8
        )

        diferencia = float(
            np.abs(
                huella.ravel().astype(float)
                - previa.astype(float)
            ).mean()
        )

        continua = (
            desplazamiento <= .025
            and escala <= .035
            and diferencia <= 12
        )

    nuevo = {
        'inicio': anterior['inicio'] if continua else ahora,
        'ultimo': ahora,
        'muestras': anterior['muestras'] + 1 if continua else 1,
        'caja': anterior['caja'] if continua else caja,
        'huella': base64.b64encode(
            huella.tobytes()
        ).decode('ascii'),
    }

    transcurrido = ahora - nuevo['inicio']

    lista = (
        transcurrido >= SEGUNDOS_ESTABLE
        and nuevo['muestras'] >= MUESTRAS_ESTABLE
    )

    resultado = {
        'valida': True,
        'lista': lista,

        'restantes': (
            max(1, math.ceil(SEGUNDOS_ESTABLE - transcurrido))
            if not lista else 0
        ),

        'mensaje': (
            'Foto capturada.'
            if lista else 'Mantén el rostro estable.'
        ),

        'rostros': [{
            'x': caja[0] - caja[2] / 2,
            'y': caja[1] - caja[3] / 2,
            'ancho': caja[2],
            'alto': caja[3],
        }],

        'progreso': min(
            1,
            transcurrido / SEGUNDOS_ESTABLE
        ),

        'estado': signing.dumps(
            nuevo,
            salt='registro.facial.estabilidad',
            compress=True
        ),
    }

    if lista:
        resultado['captura_token'] = signing.dumps(
            {
                'sha256': hashlib.sha256(
                    foto.encode('ascii')
                ).hexdigest()
            },
            salt='registro.facial.foto',
        )

    return resultado


def validar_captura(
    foto,
    captura_token,
    consentimiento,
    *,
    exigir_vitalidad=False
):
    """Validar la captura y devolver el rostro recortado."""

    if consentimiento is not True:
        raise ValidationError(
            'Debes aceptar el tratamiento de tu fotografía facial.'
        )

    if not isinstance(captura_token, str) or len(captura_token) > 1024:
        raise ValidationError(
            'Completa la captura automática del rostro.'
        )

    try:
        certificado = signing.loads(
            captura_token,
            salt='registro.facial.foto',
            max_age=600
        )

    except signing.BadSignature as exc:
        raise ValidationError(
            'La captura no es válida o venció. '
            'Vuelve a tomar la fotografía.'
        ) from exc

    if (
        not isinstance(foto, str)
        or not foto.isascii()
        or not constant_time_compare(
            certificado['sha256'],
            hashlib.sha256(
                foto.encode('ascii')
            ).hexdigest()
        )
    ):
        raise ValidationError(
            'La fotografía cambió. Repite la captura automática.'
        )

    imagen, caja, _ = analizar_fotografia(foto)

    if exigir_vitalidad:
        comprobar_vitalidad(
            codificar_fotografia(imagen)
        )

    rostro = recortar_rostro(imagen, caja)

    return codificar_fotografia(rostro)
