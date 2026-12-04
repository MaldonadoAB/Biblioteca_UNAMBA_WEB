"""Controles faciales sin cámara física, archivos ni escritura en MySQL."""
import base64
import hashlib
from unittest.mock import patch

import cv2
import numpy as np
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse

from app.forms import RegistroForm
from app.models import Usuario
from app.services import facial_service as facial
from app.reconocimiento_facial import deteccion
from app.services.usuario_service import registrar_estudiante


def imagen_prueba(imagen=None):
    if imagen is None:
        rng = np.random.default_rng(17)
        imagen = rng.integers(65, 190, (480, 640, 3), dtype=np.uint8)
    correcto, jpeg = cv2.imencode('.jpg', imagen)
    assert correcto
    return deteccion.PREFIJO_JPEG + base64.b64encode(jpeg).decode('ascii')


def certificado(foto):
    return signing.dumps({'sha256': hashlib.sha256(foto.encode('ascii')).hexdigest()}, salt='registro.facial.foto')


class CalidadFacialTests(SimpleTestCase):
    def setUp(self):
        self.foto = imagen_prueba()
        self.detector = self.enterContext(patch.object(deteccion, 'detectar_rostros', return_value=[(220, 140, 200, 200)]))

    def test_jpeg_valido_se_recodifica_para_blob(self):
        foto = facial.validar_captura(self.foto, certificado(self.foto), True)
        self.assertTrue(foto.startswith(b'\xff\xd8'))
        self.assertEqual(cv2.imdecode(np.frombuffer(foto, np.uint8), cv2.IMREAD_COLOR).shape, (480, 640, 3))

    def test_no_rostro_y_multiples_rostros(self):
        for rostros in ([], [(100, 100, 150, 150), (300, 100, 150, 150)]):
            self.detector.return_value = rostros
            with self.assertRaises(ValidationError):
                deteccion.analizar_fotografia(self.foto)

    def test_fuera_del_centro_y_tamano(self):
        for rostro in [(40, 140, 200, 200), (280, 200, 80, 80)]:
            self.detector.return_value = [rostro]
            with self.assertRaises(ValidationError):
                deteccion.analizar_fotografia(self.foto)

    def test_iluminacion_y_desenfoque(self):
        for valor, mensaje in [(15, 'Falta iluminación'), (250, 'demasiada luz'), (128, 'borrosa')]:
            with self.subTest(valor=valor):
                foto = imagen_prueba(np.full((480, 640, 3), valor, np.uint8))
                with self.assertRaisesMessage(ValidationError, mensaje):
                    deteccion.analizar_fotografia(foto)

    def test_archivos_invalidos_y_dimensiones_antes_de_descomprimir(self):
        for foto in ['', 'data:image/png;base64,AAA=', 'data:image/jpeg;base64,???',
                     imagen_prueba(np.zeros((120, 160, 3), np.uint8)),
                     deteccion.PREFIJO_JPEG + 'A' * 800_004]:
            with self.subTest(prefijo=foto[:24]):
                with self.assertRaises(ValidationError):
                    deteccion.decodificar_fotografia(foto)

    def test_consentimiento_certificado_y_foto_manipulados(self):
        for foto, token, acepta in [
            (self.foto, certificado(self.foto), False),
            (self.foto, '', True), (self.foto, 'alterado', True),
            (self.foto + 'A', certificado(self.foto), True),
        ]:
            with self.assertRaises(ValidationError):
                facial.validar_captura(foto, token, acepta)

    def test_certificado_vencido(self):
        with patch.object(facial.time, 'time', return_value=1000):
            token = certificado(self.foto)
        with patch.object(facial.time, 'time', return_value=1601):
            with self.assertRaisesMessage(ValidationError, 'venció'):
                facial.validar_captura(self.foto, token, True)

    def test_registro_sin_foto_no_llega_a_mysql(self):
        with patch('app.services.usuario_service.transaction.atomic') as atomic:
            with self.assertRaises(ValidationError):
                registrar_estudiante()
            atomic.assert_not_called()

    def test_formulario_exige_foto_token_y_consentimiento(self):
        form = RegistroForm(data={})
        self.assertFalse(form.is_valid())
        for campo in ['foto_registro', 'captura_token', 'consentimiento_facial']:
            self.assertIn(campo, form.errors)

    def test_dos_segundos_continuos(self):
        estado = ''
        with patch.object(facial.time, 'time', return_value=1000) as reloj:
            for paso in range(5):
                reloj.return_value = 1000 + paso * .5
                resultado = facial.evaluar_captura(self.foto, estado)
                self.assertEqual(resultado['lista'], paso == 4)
                estado = resultado['estado']
            self.assertIn('captura_token', resultado)
            self.assertEqual(len(resultado['rostros']), 1)
            self.assertAlmostEqual(resultado['rostros'][0]['x'], 220 / 640)

    def test_cuadro_presente_aunque_rostro_este_descentrado(self):
        self.detector.return_value = [(40, 140, 200, 200)]
        with self.assertRaises(ValidationError) as error:
            deteccion.analizar_fotografia(self.foto)
        self.assertEqual(error.exception.params['rostros'][0]['x'], 40 / 640)

    def test_movimiento_y_lag_reinician_cuenta(self):
        with patch.object(facial.time, 'time', return_value=1000) as reloj:
            primero = facial.evaluar_captura(self.foto)
            reloj.return_value = 1000.5
            self.detector.return_value = [(250, 140, 200, 200)]
            movido = facial.evaluar_captura(self.foto, primero['estado'])
            self.assertEqual(movido['restantes'], 2)
            self.assertFalse(movido['lista'])
            reloj.return_value = 1003
            perdido = facial.evaluar_captura(self.foto, movido['estado'])
            self.assertEqual(perdido['restantes'], 2)

    def test_cambios_visuales_y_estado_falso_reinician(self):
        with patch.object(facial.time, 'time', return_value=1000) as reloj:
            primero = facial.evaluar_captura(self.foto)
            reloj.return_value = 1000.5
            otra = imagen_prueba(np.random.default_rng(4).integers(115, 240, (480, 640, 3), dtype=np.uint8))
            cambiado = facial.evaluar_captura(otra, primero['estado'])
            self.assertEqual(cambiado['restantes'], 2)
            reiniciado = facial.evaluar_captura(self.foto, 'estado-falsificado')
            self.assertEqual(reiniciado['restantes'], 2)


@override_settings(ALLOWED_HOSTS=['testserver'], SECURE_SSL_REDIRECT=False)
class EndpointFacialTests(SimpleTestCase):
    def test_metodo_y_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(reverse('validar_rostro')).status_code, 405)
        self.assertEqual(client.post(reverse('validar_rostro'), {}).status_code, 403)

    def test_no_procesa_imagen_sin_consentimiento(self):
        with patch('app.views.facial_view.evaluar_captura') as evaluar:
            response = self.client.post(reverse('validar_rostro'), {'foto': 'x'})
        self.assertFalse(response.json()['valida'])
        evaluar.assert_not_called()

    def test_error_calidad_no_se_convierte_en_error_del_servidor(self):
        response = self.client.post(reverse('validar_rostro'), {'foto': 'x', 'consentimiento': 'true'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['valida'])
        self.assertEqual(response.json()['estado'], '')
        self.assertIn('no-store', response['Cache-Control'])


@override_settings(
    ALLOWED_HOSTS=['testserver'], SECURE_SSL_REDIRECT=False,
    SESSION_ENGINE='django.contrib.sessions.backends.cache',
)
class PruebaReservaTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.user = Usuario(id_usuario=77, rol='ESTUDIANTE', estado='ACTIVO',
                            password='hash-prueba', foto_registro=b'foto-propia')
        self.enterContext(patch.object(Usuario.objects, 'get', return_value=self.user))
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.user, backend='app.backends.UsuarioBackend')
        self.client.get('/')
        self.token = self.client.cookies['csrftoken'].value

    def enviar(self, **cambios):
        return self.client.post(reverse('probar_reserva'), {
            'foto': 'foto-capturada', 'captura_token': 'firma',
            'consentimiento': 'true', 'csrfmiddlewaretoken': self.token, **cambios,
        })

    def test_solo_aparece_tras_iniciar_sesion(self):
        self.assertContains(self.client.get('/'), 'Probar reserva')
        self.assertNotContains(Client().get('/'), 'id="abrirReserva"')

    def test_metodo_csrf_y_autenticacion(self):
        self.assertEqual(self.client.get(reverse('probar_reserva')).status_code, 405)
        self.assertEqual(self.client.post(reverse('probar_reserva'), {}).status_code, 403)
        self.assertEqual(Client().post(reverse('probar_reserva')).status_code, 302)

    def test_compara_solo_foto_de_usuario_actual_sin_escrituras(self):
        with patch('app.services.facial_service.validar_captura', return_value=b'nueva'):
            with patch('app.services.facial_service.comparar_fotografias', return_value={'verified': True}) as comparar:
                response = self.enviar(id_usuario='999')
        comparar.assert_called_once_with(b'foto-propia', b'nueva')
        self.assertTrue(response.json()['coincide'])
        self.assertEqual(response.json()['mensaje'], 'Identidad confirmada.')

    def test_rechaza_rostro_diferente(self):
        with patch('app.services.facial_service.validar_captura', return_value=b'nueva'):
            with patch('app.services.facial_service.comparar_fotografias', return_value={'verified': False}):
                response = self.enviar()
        self.assertFalse(response.json()['coincide'])
        self.assertIn('no coincide', response.json()['mensaje'])

    def test_sin_foto_no_compara(self):
        self.user.foto_registro = None
        with patch('app.services.facial_service.comparar_fotografias') as comparar:
            response = self.enviar()
        self.assertEqual(response.status_code, 400)
        comparar.assert_not_called()

    def test_sin_consentimiento_no_compara(self):
        with patch('app.services.facial_service.comparar_fotografias') as comparar:
            response = self.enviar(consentimiento='false')
        self.assertEqual(response.status_code, 400)
        comparar.assert_not_called()

    def test_error_tecnico_en_espanol_y_sin_detalles_internos(self):
        with patch('app.services.facial_service.validar_captura', return_value=b'nueva'):
            with patch('app.services.facial_service.comparar_fotografias', side_effect=RuntimeError('technical details')):
                with self.assertLogs('app.views.facial_view', level='ERROR'):
                    response = self.enviar()
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('technical details', response.json()['mensaje'])
        self.assertIn('Vuelve a intentarlo', response.json()['mensaje'])
