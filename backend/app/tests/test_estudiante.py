"""Flujo del estudiante sin crear BD ni escribir registros reales."""
import hashlib
from datetime import timedelta
from unittest.mock import patch

import cv2
import numpy as np
from django.contrib.auth.hashers import make_password
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.core.paginator import Paginator
from django.template.loader import get_template
from django.test import Client, RequestFactory, SimpleTestCase, override_settings
from django.urls import get_resolver, reverse
from django.utils import timezone

from app.reconocimiento_facial import vitalidad
from app.forms.historial_form import HistorialForm
from app.forms.usuario_form import CambioPasswordForm
from app.models import Categoria, Ejemplar, Libro, Prestamo, Reserva, Usuario, ValidacionFacial
from app.services import estudiante_service, panel_service, reserva_service


class ReservaEstudianteTests(SimpleTestCase):
    def setUp(self):
        self.enterContext(patch.object(transaction.Atomic, '__enter__', return_value=None))
        self.enterContext(patch.object(transaction.Atomic, '__exit__', return_value=False))
        self.user = Usuario(pk=10, rol='ESTUDIANTE', estado='ACTIVO', password='hash', foto_registro=b'registro')
        self.libro = Libro(pk=2, titulo='Física', estado=True)
        self.copia = Ejemplar(pk=3, id_libro=self.libro, estado='DISPONIBLE')
        self.reserva = Reserva(pk=4, id_usuario=self.user, id_ejemplar=self.copia, estado='PENDIENTE',
            fecha_limite_recojo=timezone.now()+timedelta(hours=24))
        self.enterContext(patch.object(Usuario.objects, 'get', return_value=self.user))
        self.enterContext(patch.object(Usuario.objects, 'select_for_update')).return_value.get.return_value = self.user
        self.stock = self.enterContext(patch.object(Ejemplar.objects, 'select_for_update'))
        self.stock.return_value.select_related.return_value.filter.return_value.order_by.return_value.first.return_value = self.copia
        self.stock.return_value.get.return_value = self.copia
        self.enterContext(patch.object(Ejemplar.objects, 'filter')).return_value.exists.return_value = True
        self.enterContext(patch.object(Libro.objects, 'filter')).return_value.exists.return_value = True
        self.pendientes = self.enterContext(patch.object(Reserva.objects, 'filter')).return_value
        self.pendientes.filter.return_value.exists.return_value = False
        self.pendientes.exclude.return_value.exists.return_value = False
        self.pendientes.exists.return_value = False
        self.pendientes.count.return_value = 0
        self.prestamos = self.enterContext(patch.object(Prestamo.objects, 'filter')).return_value
        self.prestamos.exclude.return_value = self.prestamos
        self.prestamos.filter.return_value.exists.return_value = False
        self.prestamos.exists.return_value = False
        self.prestamos.count.return_value = 0
        self.crear = self.enterContext(patch.object(Reserva.objects, 'create', return_value=self.reserva))
        self.evidencia = self.enterContext(patch.object(ValidacionFacial.objects, 'create'))
        self.movimiento = self.enterContext(patch('app.services.reserva_service.movimiento'))
        self.guardar = self.enterContext(patch.object(Ejemplar, 'save'))
        self.enterContext(patch.object(Reserva, 'save'))
        self.captura = self.enterContext(patch('app.services.reserva_service.validar_captura', return_value=b'captura'))
        self.vida = self.enterContext(patch('app.services.reserva_service.comprobar_vitalidad'))
        self.comparar = self.enterContext(patch('app.services.reserva_service.comparar_fotografias',
            return_value={'verified': True, 'distance': .12, 'threshold': .3, 'model': 'Facenet512'}))
        self.cache = self.enterContext(patch('app.services.reserva_service.cache'))
        self.cache.add.return_value = True
        self.datos = {'usuario': 10, 'libro': 2, 'nonce': 'azar', 'sesion_usuario': 'login',
            'auth': self.user.get_session_auth_hash(), 'huella': hashlib.sha256(b'registro').hexdigest(),
            'distancia': .12, 'umbral': .3, 'modelo': 'Facenet512'}
        self.sesiones = self.enterContext(patch.object(reserva_service.Session.objects, 'select_for_update'))
        self.sesion = self.sesiones.return_value.get.return_value
        self.sesion.get_decoded.return_value = {'reserva_verificada': self.datos}
        self.certificado = signing.dumps({'sesion': 'prueba', 'nonce': 'azar'}, salt=reserva_service.SALT_RESERVA)

    def confirmar(self):
        return reserva_service.confirmar_reserva_estudiante(self.user, 2, self.certificado, 'login')

    def verificar(self):
        return reserva_service.verificar_reserva_estudiante(self.user, 2, 'foto', 'firma', True, 'login')

    def test_confirmacion_integra_reserva_auditoria_y_stock(self):
        self.assertIs(self.confirmar(), self.reserva)
        self.assertEqual(self.copia.estado, 'RESERVADO')
        self.assertEqual(self.evidencia.call_args.kwargs['tipo'], 'RESERVA')
        self.assertIs(self.evidencia.call_args.kwargs['id_usuario'], self.user)
        self.assertEqual(self.crear.call_args.kwargs['estado'], 'PENDIENTE')
        plazo = self.crear.call_args.kwargs['fecha_limite_recojo']-timezone.now()
        self.assertLess(abs(plazo.total_seconds()-86400), 2)
        self.movimiento.assert_called_once()
        self.sesion.delete.assert_called_once()

    def test_sin_stock_no_guarda_ni_consume_certificado(self):
        self.stock.return_value.select_related.return_value.filter.return_value.order_by.return_value.first.return_value = None
        with self.assertRaises(ValidationError): self.confirmar()
        self.crear.assert_not_called()
        self.sesion.delete.assert_not_called()

    def test_prueba_no_puede_reutilizarse(self):
        self.confirmar()
        self.sesiones.return_value.get.side_effect = reserva_service.Session.DoesNotExist
        with self.assertRaises(ValidationError): self.confirmar()
        self.assertEqual(self.crear.call_count, 1)

    def test_prueba_vencida_o_falsificada_no_guarda(self):
        self.certificado = 'falsificada'
        with self.assertRaises(ValidationError): self.confirmar()
        self.certificado = signing.dumps({'sesion': 'prueba', 'nonce': 'azar'}, salt=reserva_service.SALT_RESERVA)
        with patch('django.core.signing.time.time', return_value=timezone.now().timestamp()+200):
            with self.assertRaises(ValidationError): self.confirmar()
        self.crear.assert_not_called()

    def test_vinculacion_impide_cambiar_usuario_libro_sesion_foto_o_password(self):
        for campo, valor in [('usuario', 999), ('libro', 999), ('sesion_usuario', 'otra'),
                             ('huella', 'otra-foto'), ('auth', 'otra-clave'), ('nonce', 'otra')]:
            with self.subTest(campo=campo):
                original = self.datos[campo]
                self.datos[campo] = valor
                with self.assertRaises(ValidationError): self.confirmar()
                self.datos[campo] = original
        self.crear.assert_not_called()

    def test_cuenta_inactiva_no_reserva(self):
        self.user.estado = 'INACTIVO'
        with self.assertRaises(PermissionDenied): self.confirmar()
        self.crear.assert_not_called()

    def test_duplicado_del_mismo_libro_impide_confirmar(self):
        self.pendientes.filter.return_value.exists.return_value = True
        with self.assertRaisesMessage(ValidationError, 'Ya tienes'): self.confirmar()
        self.crear.assert_not_called()

    def test_limite_reservas_y_prestamos(self):
        self.pendientes.count.return_value = 3
        with self.assertRaisesMessage(ValidationError, '3 reservas'): self.confirmar()
        self.pendientes.count.return_value = 0
        self.prestamos.count.return_value = 3
        with self.assertRaisesMessage(ValidationError, '3 préstamos'): self.confirmar()
        self.crear.assert_not_called()

    def test_prestamo_vencido_bloquea_nueva_reserva(self):
        self.prestamos.filter.return_value.exists.return_value = True
        with self.assertRaisesMessage(ValidationError, 'vencido'): self.confirmar()
        self.crear.assert_not_called()

    def test_verificacion_compara_foto_propia_y_no_inserta_reserva(self):
        prueba = self.enterContext(patch('app.services.reserva_service.SessionStore')).return_value
        prueba.session_key = 'prueba'
        certificado = self.verificar()
        self.vida.assert_called_once_with(b'captura')
        self.comparar.assert_called_once_with(b'registro', b'captura')
        self.assertEqual(signing.loads(certificado, salt=reserva_service.SALT_RESERVA)['sesion'], 'prueba')
        self.crear.assert_not_called()
        prueba.create.assert_called_once()

    def test_suplantacion_o_rostro_distinto_no_autorizan(self):
        emitir = self.enterContext(patch('app.services.reserva_service.SessionStore'))
        self.vida.side_effect = ValidationError('No se confirmó un rostro real.')
        with self.assertRaises(ValidationError): self.verificar()
        self.comparar.assert_not_called()
        self.vida.side_effect = None
        self.comparar.return_value = {'verified': False}
        with self.assertRaisesMessage(ValidationError, 'no coincide'): self.verificar()
        emitir.assert_not_called()
        self.crear.assert_not_called()

    def test_sin_consentimiento_no_llega_a_deepface(self):
        self.captura.side_effect = ValidationError('Acepta el consentimiento.')
        with self.assertRaises(ValidationError): self.verificar()
        self.vida.assert_not_called()
        self.comparar.assert_not_called()

    def test_estudiante_cancela_solo_su_reserva_y_libera_stock(self):
        self.enterContext(patch.object(Reserva.objects, 'values_list')).return_value.get.return_value = 3
        self.enterContext(patch.object(Reserva.objects, 'select_for_update')).return_value.get.return_value = self.reserva
        self.copia.estado = 'RESERVADO'
        reserva_service.cerrar_reserva(4, self.user)
        self.assertEqual(self.reserva.estado, 'CANCELADA')
        self.assertEqual(self.copia.estado, 'DISPONIBLE')
        self.movimiento.assert_called_once()

    def test_expiracion_libera_stock_y_registra_motivo(self):
        self.enterContext(patch.object(Reserva.objects, 'values_list')).return_value.get.return_value = 3
        self.enterContext(patch.object(Reserva.objects, 'select_for_update')).return_value.get.return_value = self.reserva
        self.copia.estado = 'RESERVADO'
        self.reserva.fecha_limite_recojo = timezone.now()-timedelta(seconds=1)
        reserva_service.cerrar_reserva(4, self.user, vencida=True)
        self.assertEqual(self.reserva.estado, 'VENCIDA')
        self.assertEqual(self.copia.estado, 'DISPONIBLE')
        self.assertEqual(self.movimiento.call_args.args[3], 'VENCIMIENTO_RESERVA')


class VitalidadTests(SimpleTestCase):
    def test_modelo_rechaza_suplantacion_y_confianza_baja(self):
        _, imagen = cv2.imencode('.jpg', np.full((480, 640, 3), 130, np.uint8))
        with patch.object(vitalidad, 'detectar_rostros', return_value=[(220, 120, 200, 200)]), patch.object(vitalidad, '_modelo') as modelo:
            for resultado in [(False, .99), (True, .6), (True, float('nan'))]:
                modelo.analyze.return_value = resultado
                with self.assertRaises(ValidationError): vitalidad.comprobar_vitalidad(imagen.tobytes())
            modelo.analyze.return_value = (True, .95)
            vitalidad.comprobar_vitalidad(imagen.tobytes())


class PasswordEstudianteTests(SimpleTestCase):
    def setUp(self):
        self.user = Usuario(pk=10, rol='ESTUDIANTE', estado='ACTIVO', password=make_password('Cedro!Luna_8742'))
        self.datos = {'old_password': 'Cedro!Luna_8742', 'new_password1': 'Brisa!Roble_9627', 'new_password2': 'Brisa!Roble_9627'}

    def test_valida_actual_coincidencia_fuerza_y_cambio_real(self):
        for cambios in [{'old_password': 'falsa'}, {'new_password2': 'distinta'},
                        {'new_password1': '123', 'new_password2': '123'},
                        {'new_password1': 'Cedro!Luna_8742', 'new_password2': 'Cedro!Luna_8742'},
                        {'new_password1': 'a'*1025, 'new_password2': 'a'*1025}]:
            with self.subTest(cambios=list(cambios)):
                self.assertFalse(CambioPasswordForm(self.user, self.datos | cambios).is_valid())
        self.assertTrue(CambioPasswordForm(self.user, self.datos).is_valid())

    def test_guarda_solo_hash_sin_cambiar_rol_ni_foto(self):
        with patch.object(transaction.Atomic, '__enter__'), patch.object(transaction.Atomic, '__exit__', return_value=False), \
             patch.object(Usuario.objects, 'select_for_update') as lock, patch.object(Usuario, 'save') as guardar:
            lock.return_value.get.return_value = self.user
            estudiante_service.cambiar_password(self.user, self.datos | {'rol': 'BIBLIOTECARIO', 'foto_registro': 'falsa'})
        self.assertTrue(self.user.check_password('Brisa!Roble_9627'))
        self.assertEqual(self.user.rol, 'ESTUDIANTE')
        guardar.assert_called_once_with(update_fields=['password'])

    def test_no_cambia_password_si_cuenta_fue_desactivada_en_paralelo(self):
        with patch.object(transaction.Atomic, '__enter__'), patch.object(transaction.Atomic, '__exit__', return_value=False), \
             patch.object(Usuario.objects, 'select_for_update') as lock, patch.object(Usuario, 'save') as guardar:
            lock.return_value.get.side_effect = Usuario.DoesNotExist
            with self.assertRaisesMessage(ValidationError, 'ya no está activa'):
                estudiante_service.cambiar_password(self.user, self.datos)
            guardar.assert_not_called()

    def test_historial_rechaza_rango_invertido_o_fechas_futuras(self):
        for datos in [{'desde': '2025-05-10', 'hasta': '2025-05-01'}, {'hasta': '9999-12-31'}, {'estado': 'INVENTADO'}]:
            self.assertFalse(HistorialForm(datos).is_valid())

    def test_identificadores_de_filtros_no_aceptan_numeros_fuera_de_rango(self):
        for valor in ['²', '１２３', '-1', '0', '999999999999999999999', '', None]:
            self.assertFalse(panel_service.id_filtro_valido(valor))
        self.assertTrue(panel_service.id_filtro_valido('123'))


class PantallasEstudianteTests(SimpleTestCase):
    def test_datos_personales_y_registros_sin_exponer_biometria_o_password(self):
        ahora = timezone.now()
        user = Usuario(pk=10, nombres='Estudiante', apellidos='Prueba', codigo_estudiante='123456',
            correo='123456@unamba.edu.pe', rol='ESTUDIANTE', estado='ACTIVO',
            password='HASH_PRIVADO', foto_registro=b'FOTO_PRIVADA')
        categoria = Categoria(pk=1, nombre='Ciencia')
        libro = Libro(pk=2, titulo='Física aplicada', autor='Autora', id_categoria=categoria)
        libro.disponibles = 2
        libro.tiene_portada = True
        libro._prefetched_objects_cache = {'libroescuelaprofesional_set': []}
        copia = Ejemplar(pk=3, id_libro=libro, codigo_inventario='UNAMBA-TEST')
        reserva = Reserva(pk=4, id_usuario=user, id_ejemplar=copia, estado='PENDIENTE',
            fecha_reserva=ahora, fecha_limite_recojo=ahora+timedelta(hours=24))
        reserva.estado_actual = 'PENDIENTE'
        reserva.tiene_portada = True
        prestamo = Prestamo(pk=5, id_reserva=reserva, estado='ACTIVO',
            fecha_prestamo=ahora, fecha_vencimiento=ahora+timedelta(days=2))
        prestamo.estado_actual = 'ACTIVO'
        prestamo.tiene_portada = True
        prestamo.dias_restantes = 2
        evento = {'tipo_evento': 'reserva', 'libro_titulo': libro.titulo,
            'fecha': ahora, 'estado_evento': 'PENDIENTE', 'reserva_pk': 4}
        request = RequestFactory().get('/mi-cuenta/')
        request.user = user
        request.session = {}
        pantallas = {
            'panel': {'recomendados': [libro], 'recientes': [libro], 'disponibles': [libro]},
            'catalogo': {'pagina': Paginator([libro], 20).page(1)},
            'detalle_libro': {'libro': libro},
            'reservar': {'libro': libro},
            'reservas': {'pagina': Paginator([reserva], 20).page(1)},
            'detalle_reserva': {'reserva': reserva, 'prestamo': prestamo},
            'prestamos': {'pagina': Paginator([prestamo], 20).page(1)},
            'historial': {'form': HistorialForm(), 'pagina': Paginator([evento], 20).page(1)},
            'perfil': {'form': CambioPasswordForm(user)},
        }
        for nombre, contexto in pantallas.items():
            with self.subTest(pantalla=nombre):
                html = get_template('estudiante/'+nombre+'.html').render({'titulo': nombre, **contexto}, request)
                self.assertIn('Mi perfil', html)
                self.assertNotIn('HASH_PRIVADO', html)
                self.assertNotIn('FOTO_PRIVADA', html)
                if nombre != 'perfil': self.assertIn(libro.titulo, html)


@override_settings(ALLOWED_HOSTS=['testserver'], SESSION_ENGINE='django.contrib.sessions.backends.cache')
class PermisosEstudianteTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.user = Usuario(pk=10, rol='ESTUDIANTE', estado='ACTIVO', password='hash')
        self.get = self.enterContext(patch.object(Usuario.objects, 'get', return_value=self.user))

    def test_panel_bibliotecario_no_accede_a_rutas_de_estudiante(self):
        self.user.rol = 'BIBLIOTECARIO'
        client = Client()
        client.force_login(self.user, backend='app.backends.UsuarioBackend')
        for pattern in get_resolver().url_patterns:
            if not getattr(pattern, 'name', '') or not pattern.name.startswith('est_'): continue
            url = reverse(pattern.name, kwargs={'pk': 1} if '<int:pk>' in str(pattern.pattern) else {})
            with self.subTest(ruta=url):
                self.assertIn(client.get(url).status_code, (403, 405))
                self.assertIn(client.post(url).status_code, (403, 405))
        self.assertRedirects(client.get(reverse('mi_cuenta')), reverse('bib_inicio'), fetch_redirect_response=False)

    def test_rutas_anonimas_exigen_sesion(self):
        for nombre in ['est_catalogo', 'est_reservas', 'est_prestamos', 'est_historial', 'est_perfil']:
            self.assertEqual(Client().get(reverse(nombre)).status_code, 302)

    def test_ownership_se_aplica_en_reservas_prestamos_y_devoluciones(self):
        for qs in [estudiante_service.mis_reservas(self.user), estudiante_service.mis_prestamos(self.user), estudiante_service.mis_devoluciones(self.user)]:
            sql, params = qs.query.sql_with_params()
            self.assertIn(self.user.pk, params)
            self.assertIn('id_usuario', sql)
            self.assertNotIn('`password`', sql)
            self.assertNotIn('`foto_registro`', sql)

    def test_no_consulta_ni_cancela_reservas_ajenas(self):
        client = Client()
        client.force_login(self.user, backend='app.backends.UsuarioBackend')
        with patch('app.services.estudiante_service.mis_reservas', return_value=Reserva.objects.none()), \
             patch('app.views.reserva_view.mis_reservas', return_value=Reserva.objects.none()), \
             patch('app.services.reserva_service.cerrar_reserva') as cerrar:
            self.assertEqual(client.get(reverse('est_reserva_detalle', args=[999])).status_code, 404)
            self.assertEqual(client.post(reverse('est_cancelar_reserva', args=[999])).status_code, 404)
            cerrar.assert_not_called()

    def test_mutaciones_exigen_csrf_y_post(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user, backend='app.backends.UsuarioBackend')
        for nombre, args in [('est_verificar_reserva', [2]), ('est_confirmar_reserva', [2]),
                             ('est_cancelar_reserva', [4]), ('est_actualizar', [])]:
            url = reverse(nombre, args=args)
            self.assertEqual(client.get(url).status_code, 405)
            self.assertEqual(client.post(url).status_code, 403)
        self.assertEqual(client.post(reverse('est_perfil')).status_code, 403)

    def test_cambio_password_conserva_sesion_actual_e_invalida_otra(self):
        self.user.password = make_password('Cedro!Luna_8742')
        client = Client()
        otro = Client()
        for navegador in (client, otro):
            navegador.force_login(self.user, backend='app.backends.UsuarioBackend')
        nuevo = Usuario(pk=10, rol='ESTUDIANTE', estado='ACTIVO', password=make_password('Brisa!Roble_9627'))
        with patch('app.services.estudiante_service.cambiar_password', return_value=nuevo):
            response = client.post(reverse('est_perfil'), {'old_password': 'Cedro!Luna_8742',
                'new_password1': 'Brisa!Roble_9627', 'new_password2': 'Brisa!Roble_9627'})
        self.assertRedirects(response, reverse('est_perfil'), fetch_redirect_response=False)
        self.assertEqual(client.session['_auth_user_hash'], nuevo.get_session_auth_hash())
        self.get.return_value = nuevo
        self.assertEqual(otro.get(reverse('mi_cuenta')).status_code, 302)
